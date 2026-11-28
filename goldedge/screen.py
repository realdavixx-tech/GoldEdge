"""One fixed, descriptive discovery screen. Private raw inputs, repeatable aggregate output."""
from bisect import bisect_left
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from hashlib import sha256
import json
import lzma
from math import log, sqrt, ceil
from pathlib import Path
from statistics import median, mean
from struct import Struct
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError
from urllib.request import urlopen

from .instruments import MARKETS
from .ledger import ROOT
from .risk import Quote
from .protocol import DISCOVERY_END, DISCOVERY_START

RECORD = Struct(">IIIff")
METRICS = ("fresh_grid_pct", "fill_pct_of_fresh", "spread_roundtrip_bp", "latency_drag_bp",
           "rms_5m_bp", "base_fraction", "stress_fraction", "max_abs_5m_over_rms",
           "p95_spread_bp", "opposite_sign_5m_fraction", "ticks")


def schedule(plan):
    if "day" in plan:
        return [(date.fromisoformat(plan["day"]), 14)]
    dates = []
    for year in plan["years"]:
        for month in plan["months"]:
            first = date(year, month, 1)
            dates.append((first + timedelta(days=(1-first.weekday()) % 7), plan["hour_utc"]))
    return dates


def data_url(symbol, day, hour):
    if not DISCOVERY_START.date() <= day < DISCOVERY_END.date() or not 0 <= hour <= 23:
        raise ValueError("screen accepts discovery hours only")
    feed = MARKETS[symbol]["feed"]
    return f"https://www.dukascopy.com/datafeed/{feed}/{day.year}/{day.month-1:02}/{day.day:02}/{hour:02}h_ticks.bi5"


def decode(data):
    raw = lzma.decompress(data)
    if not raw or len(raw) % RECORD.size:
        raise ValueError("empty or truncated tick stream")
    quotes = []
    prev = -1
    for stamp, ask, bid, _, _ in RECORD.iter_unpack(raw):
        if not prev <= stamp < 3600000 or not 0 < bid <= ask:
            raise ValueError("unordered or invalid bid/ask tick")
        quotes.append((stamp, bid, ask))
        prev = stamp
    return quotes


def ticks(symbol, day, hour, cache, download, expected=None):
    url = data_url(symbol, day, hour)
    path = cache / MARKETS[symbol]["feed"] / day.isoformat() / f"{hour:02}.bi5"
    cached = path.is_file()
    if not cached and not download:
        raise FileNotFoundError("hour is missing from local cache")
    if cached:
        data = path.read_bytes()
    else:
        with urlopen(url, timeout=25) as response:
            data = response.read()
    digest = sha256(data).hexdigest()
    if expected and expected != digest:
        raise ValueError(f"source content changed; new digest {digest}. Register a new source version")
    quotes = decode(data)
    if not cached:
        path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
            tmp.write(data)
        Path(tmp.name).replace(path)
    return quotes, digest, len(data)


def source_quotes(symbol, day, hour, cache, download=False, expected=None):
    """Yield canonical symbol-tagged UTC quotes for research/execution replay."""
    records, _, _ = ticks(symbol, day, hour, cache, download, expected)
    start = datetime.combine(day, time(hour), tzinfo=UTC)
    divisor = Decimal(MARKETS[symbol]["price_divisor"])
    for ms, bid, ask in records:
        yield Quote(start+timedelta(milliseconds=ms), Decimal(bid)/divisor, Decimal(ask)/divisor, symbol)


def measure(quotes, clock):
    # Integer quote units cancel in bp and cost/volatility ratios.
    times = [q[0] for q in quotes]
    mids, halves, adverse, spreads = {}, {}, {}, []
    for minute in range(1, 61):
        intent = 60000 * minute
        prior = bisect_left(times, intent) - 1
        if prior < 0 or intent-times[prior] > clock["max_age_ms"]:
            continue
        _, bid, ask = quotes[prior]
        mid = (bid+ask)/2
        mids[minute] = mid
        halves[minute] = (ask-bid)/2
        spreads.append(10000*(ask-bid)/mid)
        after = bisect_left(times, intent+clock["latency_ms"])
        if after < len(quotes) and times[after]-intent <= clock["max_wait_ms"]:
            _, next_bid, next_ask = quotes[after]
            adverse[minute] = (max(next_ask-ask, 0) + max(bid-next_bid, 0))/2
    returns, base, stressed, sides, delays = {}, [], [], [], []
    for start in range(1, 56):
        end = start+5
        if start not in mids or end not in mids:
            continue
        returns[start] = 10000*log(mids[end]/mids[start])
        if start not in adverse or end not in adverse:
            continue
        bp = 10000/mids[start]
        spread = bp*(halves[start]+halves[end])
        drift = bp*(adverse[start]+adverse[end])
        sides.append(spread)
        delays.append(drift)
        base.append(spread+drift)
        stressed.append(2*(spread+drift)+1)
    n = len(mids)
    rms = sqrt(mean(r*r for r in returns.values())) if returns else 0
    # Fixed non-overlapping intervals; never join across missing or zero returns.
    products = [returns[m]*returns[m+5] for m in range(5, 55, 5)
                if returns.get(m) and returns.get(m+5)]
    return {
        "ticks":len(quotes), "fresh_minutes":n, "valid_returns":len(returns),
        "valid_roundtrips":len(base), "fresh_grid_pct":100*n/60,
        "fill_pct_of_fresh":100*len(adverse)/n if n else None,
        "p95_spread_bp":sorted(spreads)[ceil(.95*n)-1] if n else None,
        "spread_roundtrip_bp":median(sides) if sides else None,
        "latency_drag_bp":median(delays) if delays else None, "rms_5m_bp":rms,
        "base_fraction":median(base)/rms if base and rms else None,
        "stress_fraction":median(stressed)/rms if base and rms else None,
        "max_abs_5m_over_rms":max(abs(v) for v in returns.values())/rms if rms else None,
        "opposite_sign_5m_fraction":mean(p<0 for p in products) if products else None,
        "eligible":bool(n>=54 and len(returns)>=40 and len(base)>=35 and rms>0)
    }


def aggregate(rows, symbols):
    by_day = {}
    for row in rows:
        if row.get("eligible"):
            by_day.setdefault(row["day"],set()).add(row["instrument"])
    common = sorted(day for day, present in by_day.items() if present == set(symbols))
    summary = {}
    for symbol in symbols:
        selected = [r for r in rows if r["instrument"]==symbol and r["day"] in common]
        metrics = {}
        for key in METRICS:
            vals = [r[key] for r in selected if r.get(key) is not None]
            metrics[key] = median(vals) if vals else None
        summary[symbol] = metrics
    return common, summary


def run_screen(plan, cache, download, evidence):
    snapshots = ROOT/"experiments"/"results"/(plan["id"]+".json")
    previous = json.loads(snapshots.read_text()) if snapshots.exists() else {}
    expected = {r["url"]:r["sha256"] for r in previous.get("hours",[]) if "sha256" in r}
    clock = plan.get("clock", {"latency_ms":250,"max_wait_ms":5000,"max_age_ms":10000})
    rows = []
    paused = False
    for day, hour in schedule(plan):
        for symbol in plan["universe"]:
            url = data_url(symbol,day,hour)
            row = {"instrument":symbol,"day":day.isoformat(),"hour_utc":hour,"url":url}
            try:
                quotes, digest, size = ticks(symbol,day,hour,cache,download and not paused,expected.get(url))
                row.update(sha256=digest, bytes=size, **measure(quotes, clock))
            except HTTPError as exc:
                paused = exc.code == 429
                row.update(eligible=False, error=str(exc), retry_after=exc.headers.get("Retry-After"))
            except (OSError, ValueError, EOFError, lzma.LZMAError) as exc:
                row.update(eligible=False, error="provider rate limit; resume later" if paused and isinstance(exc, FileNotFoundError) else str(exc))
            rows.append(row)
    common, summary = aggregate(rows, plan["universe"])
    evidence.update(plan=plan["id"], hours=rows, common_dates=common, medians=summary,
                    clock=clock, selection="undecided", broker_calibration="pending")
    if len(common) < (1 if "day" in plan else 12):
        return "inconclusive"
    return "completed"
