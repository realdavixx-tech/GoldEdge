"""Causal OHLC signal reference. Accepts supplied bars and has no market loader."""

import hashlib
import json
import math
import operator
from pathlib import Path
from statistics import pstdev


MANIFEST = Path(__file__).resolve().parents[1] / "experiments" / "ohlc-screen-30.json"
PRICE_COLUMNS = ("O", "H", "L", "C", "session_open", "prior_close")
INPUTS = {*PRICE_COLUMNS, "TR", "session_bar", "a"}
POINTWISE = {
    "add": operator.add, "sub": operator.sub, "mul": operator.mul,
    "div": lambda x, y: x / y if y else None,
    "gt": operator.gt, "ge": operator.ge, "lt": operator.lt, "le": operator.le,
}
WINDOWS = {"lag", "sma", "ema", "std", "max", "min", "er", "rsi"}


def _resolve(expression, params, names, used):
    if isinstance(expression, str):
        if expression.startswith("$"):
            key = expression[1:]
            used.add(key)
            return _resolve(params[key], {}, set(), set())
        if expression in names:
            return expression
    elif type(expression) in (int, float) and math.isfinite(expression):
        return expression
    elif isinstance(expression, list) and expression:
        op, *args = expression
        if ((op in POINTWISE or op in WINDOWS) and len(args) == 2
                or op == "abs" and len(args) == 1
                or op == "all" and len(args) >= 2):
            operands = [_resolve(arg, params, names, used) for arg in args]
            if op in WINDOWS and (type(operands[1]) is not int or operands[1] < 1):
                raise ValueError(f"{op} requires a positive integer window")
            return [op, *operands]
    raise ValueError(f"Invalid expression {expression!r}")


def resolve_trial(manifest, trial):
    """Bind the one declared instrument, session and parameter choice for a trial."""
    spec = manifest["templates"][trial["template"]]
    instrument = manifest["instruments"][trial["instrument"]]
    common = manifest["common"]
    profile_key = common["swing_profile"] if trial["timeframe"] == "D1" else instrument["intraday_profile"]
    names, used, features = set(INPUTS), set(), {}
    params = trial["params"]
    for name, expression in spec["features"]:
        if name in names:
            raise ValueError(f"Duplicate feature {name}")
        features[name] = _resolve(expression, params, names, used)
        names.add(name)
    entry = _resolve(spec["entry"], params, names, used)
    exit_rule = _resolve(spec["exit"], params, names, used) if spec["exit"] is not None else None
    if used != params.keys():
        raise ValueError(f"Unused parameters in {trial['id']}")
    return {**trial, "instrument_spec": instrument, "profile": manifest["profiles"][profile_key],
            "common": common, "date_limits_utc": manifest["date_limits_utc"],
            "features": features, "entry": entry, "exit": exit_rule}


def trial_digest(spec):
    """Hash resolved math, feature order, market, profile and common assumptions."""
    canonical = {**spec, "features": list(spec["features"].items())}
    encoded = json.dumps(canonical, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def load_trials(path=MANIFEST):
    """Read the fixed manifest and return ordered, runnable signal specifications."""
    manifest = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = manifest["trials"]
    bounds = {"start_inclusive": "2015-01-01T00:00:00Z", "end_exclusive": "2022-01-01T00:00:00Z"}
    if (manifest["schema_version"] != 1 or manifest["expected_trials"] != 30
            or manifest["date_limits_utc"] != bounds
            or [row["id"] for row in rows] != [f"OHLC30-{i:02}" for i in range(1, 31)]):
        raise ValueError("Unexpected schema, discovery bounds, count or trial IDs")
    trials = {}
    fingerprints = set()
    metadata = {"id", "template", "params", "initial_status"}
    for row in rows:
        target = row["target_r"]
        if (row["initial_status"] != "unrun" or row["directions"] not in {"both", "long_only"}
                or row["timeframe"] not in {"M5", "M15", "M30", "H1", "D1"}
                or not math.isfinite(row["stop_atr"]) or row["stop_atr"] <= 0
                or target is not None and (not math.isfinite(target) or target <= 0)
                or type(row["risk_bp"]) is not int or not 1 <= row["risk_bp"] <= 20
                or type(row["max_hold_bars"]) is not int or row["max_hold_bars"] < 1):
            raise ValueError(f"Invalid trial fields in {row['id']}")
        spec = resolve_trial(manifest, row)
        fingerprint = trial_digest({k: v for k, v in spec.items() if k not in metadata})
        if fingerprint in fingerprints:
            raise ValueError(f"Duplicate configuration in {row['id']}")
        fingerprints.add(fingerprint)
        trials[row["id"]] = spec
    return trials


def _average(values):
    return sum(values) / len(values)


def _momentum(values, op):
    changes = [right - left for left, right in zip(values, values[1:])]
    movement = sum(map(abs, changes))
    if op == "er":
        return abs(values[-1] - values[0]) / movement if movement else 0
    return 100 * sum(max(change, 0) for change in changes) / movement if movement else 50


def _indicator(op, series, count):
    if op == "lag":
        return ([None] * count + series)[:len(series)]
    width = count + (op in {"er", "rsi"})
    window_fn = {"sma": _average, "ema": _average, "std": pstdev, "max": max, "min": min,
                 "er": lambda v: _momentum(v, "er"), "rsi": lambda v: _momentum(v, "rsi")}[op]
    result = []
    previous = None
    for i, value in enumerate(series):
        if op == "ema" and previous is not None and value is not None:
            current = previous + 2 / (count + 1) * (value - previous)
        else:
            window = series[max(0, i - width + 1):i + 1]
            current = window_fn(window) if len(window) == width and None not in window else None
        result.append(current)
        previous = current
    return result


def _evaluate(expr, columns, length):
    if isinstance(expr, str):
        return columns[expr]
    if not isinstance(expr, list):
        return [expr] * length
    op, *args = expr
    if op in WINDOWS:
        return _indicator(op, _evaluate(args[0], columns, length), args[1])
    operands = [_evaluate(arg, columns, length) for arg in args]
    if op == "all":
        return [False if False in items else None if None in items else True for items in zip(*operands)]
    fn = abs if op == "abs" else POINTWISE[op]
    return [fn(*items) if None not in items else None for items in zip(*operands)]


def _columns(bars, side, daily, atr_lookback):
    columns = {key: [] for key in INPUTS if key != "a"}
    previous_close = None
    for bar in bars:
        index = bar["session_bar"]
        if type(index) is not int or index < 1:
            raise ValueError("session_bar must be a positive scheduled index")
        o, h, low, c = (bar[key] for key in ("O", "H", "L", "C"))
        prices = (o, h, low, c)
        missing = all(v is None for v in prices)
        if not missing and (not all(v is not None and math.isfinite(v) and v > 0 for v in prices)
                            or not low <= min(o, c) <= max(o, c) <= h):
            raise ValueError("Invalid OHLC row")
        tr = None
        if not missing:
            if not daily and index == 1:
                tr = h - low
            elif previous_close is not None:
                tr = max(h - low, abs(h - previous_close), abs(low - previous_close))
        sources = {**bar, "H": h if side == 1 else low, "L": low if side == 1 else h}
        for key in PRICE_COLUMNS:
            value = sources.get(key)
            if value is not None and (not math.isfinite(value) or value <= 0):
                raise ValueError(f"Invalid {key} anchor")
            columns[key].append(side * value if value is not None else None)
        columns["TR"].append(tr)
        columns["session_bar"].append(index)
        previous_close = c
    columns["a"] = _indicator("sma", columns["TR"], atr_lookback)
    return columns


def evaluate_trial(spec, bars):
    """Return one decision per scheduled input bar, in order, before execution gates.

    Null OHLC denotes a missing scheduled bar. The caller supplies scheduled
    session indices and any required opening/previous-close anchors. This
    function neither accesses prices outside its argument nor simulates fills.
    """
    length = len(bars)
    atr_lookback = spec["common"]["atr_lookback"]
    daily = spec["timeframe"] == "D1"
    decisions = []
    atr_values = []
    for side in (1, -1) if spec["directions"] == "both" else (1,):
        columns = _columns(bars, side, daily, atr_lookback)
        atr_values = columns["a"]
        for name, expr in spec["features"].items():
            columns[name] = _evaluate(expr, columns, length)
        entries = _evaluate(spec["entry"], columns, length)
        exits = [False] * length if spec["exit"] is None else _evaluate(spec["exit"], columns, length)
        decisions.append((entries, exits))
    long_entry, long_exit = decisions[0]
    short_entry, short_exit = decisions[1] if len(decisions) == 2 else ([False] * length, [False] * length)
    result = []
    for i, (buy, sell, atr) in enumerate(zip(long_entry, short_entry, atr_values)):
        distance = spec["stop_atr"] * atr if atr is not None and atr > 0 else None
        ready = distance is not None and buy is not None and sell is not None
        side = int(buy) - int(sell) if ready else None
        result.append({"entry_side": side, "stop_distance": distance, "exit_long": long_exit[i],
                       "exit_short": short_exit[i]})
    return result
