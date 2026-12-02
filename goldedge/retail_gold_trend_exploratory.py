"""Observed 10:30 gold trend returns at one ounce per model position."""
from bisect import bisect_left
from collections import Counter
import csv
from datetime import timedelta
import json

from .continuous_full import DAYS, digest
from .data_qa import SOURCE_ID, require
from .discovery_replay import decode_day
from .execution import Quote
from .fast_replay import rounded_price
from .hyp002_core import SCENARIOS, scenario_quote
from .hyp002_runner import MANIFEST_SHA
from .qa_sessions import local_to_utc
from .retail_exploratory import INITIAL

TIMING_SHA = "aa591d6f6b226b1c33fa6e83a51dd048e3d4e49d88ac5c304040be3f0c284e24"
FINANCING = {"base": .10, "stress": .40}
WEEKDAYS = tuple(day for day in DAYS if day.weekday() < 5)


class Trend:
    def __init__(self):
        self.seed = []
        self.ema = {16: None, 64: None}
        self.previous = None

    def observe(self, close):
        if len(self.seed) < 64:
            self.seed.append(close)
        for span, value in self.ema.items():
            if value is not None:
                self.ema[span] += (close - value) * (2 / (span + 1))
            elif len(self.seed) == span:
                self.ema[span] = sum(self.seed[:span]) / span
        current = None if self.ema[64] is None else self.ema[16] - self.ema[64]
        previous, self.previous = self.previous, current
        if previous is None or current is None:
            return 0
        if previous <= 0 < current:
            return 1
        if previous >= 0 > current:
            return -1
        return 0


def fill_quote(stamps, bid, ask, clock, latency):
    start = bisect_left(stamps, clock + latency)
    stop = bisect_left(stamps, clock + 30_001)
    for i in range(start, stop):
        if ask[i] > bid[i]:
            return Quote(int(stamps[i]), float(bid[i]), float(ask[i]))
    return None


class Position:
    def __init__(self, day, q, direction, settings):
        self.day = day
        self.entry_ms = q.ts
        self.direction = direction
        self.entry = self.price(q, direction, settings)

    @staticmethod
    def price(q, side, settings):
        return rounded_price(q.ask if side == 1 else q.bid, side, settings.slippage, .01)

    def liquidate(self, day, q, cost, reason):
        settings = SCENARIOS[cost]
        price = self.price(q, -self.direction, settings)
        financing = FINANCING[cost] * (day - self.day).days
        fees = 2 * settings.fee / 100
        pnl = self.direction * (price - self.entry) - fees - financing
        return {"entry_day": str(self.day), "exit_day": str(day), "entry_ms": self.entry_ms,
                "exit_ms": q.ts, "entry_price": self.entry, "exit_price": price,
                "direction": self.direction, "quantity_oz": 1, "fees_usd": fees,
                "financing_usd": financing, "exit_reason": reason, "net_usd": pnl}


def collect(source, manifest, timing):
    for day in WEEKDAYS:
        key = str(day)
        record = manifest[key]
        row = dict(day=key, archive_status=record["status"], anchor_ready=False,
                   close_age_ms=None, next_wait_ms=None)
        quotes = {}
        close = None
        if record["status"] == "saved":
            path = source / str(day.year) / key / "ticks.parquet"
            frame = decode_day(day, record, path.read_bytes())
            stamps, bid, ask = (frame[column].to_numpy() for column in ("ts", "bid", "ask"))
            boundary = local_to_utc(day, 10) + timedelta(minutes=30)
            clock = int(boundary.timestamp() * 1000)
            i = bisect_left(stamps, clock)
            prior = clock - int(stamps[i - 1]) if i else None
            later = int(stamps[i]) - clock if i < len(stamps) else None
            row.update(close_age_ms=prior, next_wait_ms=later)
            if (prior is not None and prior <= 10_000 and later is not None
                    and later <= 10_000 and ask[i - 1] > bid[i - 1] and ask[i] > bid[i]):
                row["anchor_ready"] = True
                close = (float(bid[i - 1]) + float(ask[i - 1])) / 2
            if row["anchor_ready"] or day == WEEKDAYS[-1]:
                for cost, scenario in SCENARIOS.items():
                    quotes[cost] = fill_quote(stamps, bid, ask, clock, scenario.latency_ms)
        for field, key in (("close_age_ms", "bar_prior_age_ms"), ("next_wait_ms", "bar_next_wait_ms")):
            actual = "" if row[field] is None else str(row[field])
            require(actual == timing[row["day"]][key], "Trend timing changed")
        yield day, row, close, quotes


def analyze(root, qualification):
    source = root / "data-cont-002" / "results" / SOURCE_ID
    manifest_path = source / "manifest.json"
    timing_path = qualification / "days.csv"
    require(digest(manifest_path) == MANIFEST_SHA, "Original archive manifest changed")
    require(digest(timing_path) == TIMING_SHA, "QA timing rows changed")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest = {row["date"]: row for row in manifest["rows"]}
    require(tuple(manifest) == tuple(map(str, DAYS)), "Unexpected discovery calendar")
    with timing_path.open(encoding="utf-8", newline="") as stream:
        timing = {row["day"]: row for row in csv.DictReader(stream)}
    labels = [f"{arm}_{cost}" for cost in SCENARIOS for arm in ("trend", "long")]
    balances = dict.fromkeys(labels, INITIAL)
    positions = dict.fromkeys(labels)
    paths = {label: [] for label in [*labels, "flat"]}
    trend = Trend()
    counts = Counter()
    trades, days = [], []
    for day, row, close, quotes in collect(source, manifest, timing):
        days.append(row)
        counts["anchor_ready"] += row["anchor_ready"]
        counts["anchor_missing"] += not row["anchor_ready"]
        direction = trend.observe(close) if close is not None else 0
        row["signal_direction"] = direction
        counts["cross_up"] += direction == 1
        counts["cross_down"] += direction == -1
        terminal = day == WEEKDAYS[-1]
        for cost, scenario in SCENARIOS.items():
            q = quotes.get(cost)
            row[cost + "_quote_available"] = q is not None
            counts[cost + "_cross_missing_quote"] += bool(direction and q is None and not terminal)
            if q is None:
                continue
            q = scenario_quote(q, scenario)
            for arm, side in (("trend", direction), ("long", 1)):
                label = f"{arm}_{cost}"
                position = positions[label]
                if position is not None and (direction or terminal):
                    reason = "terminal" if terminal else "cross"
                    record = position.liquidate(day, q, cost, reason)
                    trades.append(dict(record, series=label))
                    balances[label] += record["net_usd"]
                    position = None
                if direction and not terminal:
                    position = Position(day, q, side, scenario)
                positions[label] = position
                equity = balances[label]
                if position:
                    equity += position.liquidate(day, q, cost, "mark")["net_usd"]
                paths[label].append((str(day), equity))
        if quotes.get("base") is not None:
            paths["flat"].append((str(day), INITIAL))
    require(counts["anchor_ready"] == 1797, "Observed trend anchor count changed")
    unresolved = [label for label, position in positions.items() if position is not None]
    return {"manifest_sha256": MANIFEST_SHA, "timing_sha256": TIMING_SHA,
            "counts": counts, "terminal_unresolved": unresolved,
            "financing_usd_per_oz_calendar_day": FINANCING}, days, trades, paths
