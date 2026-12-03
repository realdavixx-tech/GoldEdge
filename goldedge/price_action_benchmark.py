"""Synthetic-only BOOK-010 throughput benchmark; no file/registry access.

Run from the existing checkout:
    python -m goldedge.price_action_benchmark --days 16 --workers 1 4 8

Synthetic fixtures are not empirical strategy observations. Report exact
output parity against the serial run before proposing parallel replay.
"""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from hashlib import sha256
from time import perf_counter
import json
import random

from .execution import Quote, check
from .price_action_discovery import day_record, encode, variants
from .price_action_session import SessionClock
from .price_action_discovery_data import EXPECTED_TICKS


def make_quotes(seed, count):
    """Fixed-seed fabricated quote stream, unrelated to any provider data."""
    check(type(seed) is int and type(count) is int and count >= 7000,
          "Invalid synthetic fixture")
    rng = random.Random(seed)
    clock = SessionClock.london_discovery(date(2015, 1, 2))
    duration = clock.end_ms-clock.start_ms
    mid = 110000
    out = []
    for i in range(count):
        mid += rng.choice((-2, -1, 0, 0, 0, 1, 2))
        spread = rng.choice((2, 3, 3, 4))
        bid = mid-spread//2
        ask = bid+spread
        ts = clock.start_ms+(i*duration)//count
        out.append(Quote(ts, bid/100000, ask/100000))
    return tuple(out)


def evaluate(task):
    seed, count = task
    quotes = make_quotes(seed, count)
    day = date(2015, 1, 2)
    records = [day_record(day, v, quotes) for v in variants()]
    digest = sha256(encode(records).encode()).hexdigest()
    return digest


def measure(tasks, workers):
    start = perf_counter()
    if workers == 1:
        digests = tuple(map(evaluate, tasks))
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            digests = tuple(pool.map(evaluate, tasks))
    seconds = perf_counter()-start
    return digests, seconds


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=16)
    parser.add_argument("--ticks", type=int, default=16000)
    parser.add_argument("--workers", type=int, nargs="+", default=[1, 4, 8])
    args = parser.parse_args()
    check(1 <= args.days <= 128 and 7000 <= args.ticks <= 100000,
          "Synthetic benchmark size out of bounds")
    check(all(1 <= w <= 32 for w in args.workers), "Worker count out of bounds")
    check(args.workers[0] == 1 and len(set(args.workers)) == len(args.workers),
          "Start with one worker and use distinct worker counts")
    tasks = [(271828+i, args.ticks) for i in range(args.days)]
    raw = args.days*args.ticks
    reference = None
    serial_seconds = None
    print(json.dumps({"scope": "synthetic only", "days": args.days,
                      "ticks_per_day": args.ticks, "variants": 14,
                      "raw_events": raw}), flush=True)
    for workers in args.workers:
        digests, seconds = measure(tasks, workers)
        if reference is None:
            reference, serial_seconds = digests, seconds
        exact = digests == reference
        print(json.dumps({
            "workers": workers,
            "seconds": seconds,
            "speedup": serial_seconds/seconds,
            "exact": exact,
            "fingerprint": sha256("\n".join(digests).encode()).hexdigest(),
            "raw_ticks_per_second_all_variants": raw/seconds,
            "projected_archive_hours": EXPECTED_TICKS/raw*seconds/3600,
        }), flush=True)
        check(exact, "Parallel synthetic evidence differs from serial")


if __name__ == "__main__":
    main()
