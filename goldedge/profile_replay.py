"""Profile synthetic replay with real gzip output, without archive or registry access."""
import argparse
import cProfile
import csv
import gzip
import hashlib
import io
import json
import pstats
import tempfile
import time
from contextlib import ExitStack
from pathlib import Path

from .benchmark_replay import fixture
from .execution import check
from .fast_replay import FastScenarioRun, clear_caches, rounded_price, widened_prices
from .hyp002_core import ARMS, SCENARIOS, day_signals
from .hyp002_runner import ScenarioRun, process_day, metrics
from .discovery_replay import bounds


def replay_gzip(dataset, cls, folder):
    folder.mkdir()
    runs = {}
    decisions = []
    dates = []
    with ExitStack() as stack:
        for name, scenario in SCENARIOS.items():
            handle = stack.enter_context(gzip.open(folder / (name + ".csv.gz"),
                "xt", encoding="utf-8", newline="", compresslevel=1))
            writer = csv.writer(handle)
            writer.writerow(["quote_ms", "decision_ms", *ARMS])
            runs[name] = cls(scenario, writer)
        for day, quotes in dataset:
            rows = list(day_signals(day, quotes))
            decisions.extend(rows)
            if day.weekday() < 5:
                dates.append(str(day))
            process_day(day, quotes, rows, runs)
        for run in runs.values():
            run.terminal(bounds(dataset[-1][0])[1] - 1)
    hashes = {}
    sizes = {}
    for name in runs:
        p = folder / (name + ".csv.gz")
        sizes[name] = p.stat().st_size
        h = hashlib.sha256()
        with gzip.open(p, "rb") as f:
            for block in iter(lambda: f.read(1024 * 1024), b""):
                h.update(block)
        hashes[name] = h.hexdigest()
    result = {"decisions": decisions, "scenarios": {
        k: {"records": r.records, "issues": r.issues, "counts": dict(r.counts),
            "paths": {a: vars(p) for a, p in r.paths.items()},
            "metrics": metrics(r, dates), "marks_sha256": hashes[k]}
        for k, r in runs.items()}}
    return result, sizes


def run(days=5, ticks=10000, pattern="diverse", top=20):
    check(type(top) is int and 1 <= top <= 100, "Profile rows must be 1..100")
    dataset = fixture(days, ticks, pattern)
    timings = {}
    profiles = {}
    outputs = {}
    sizes = {}
    caches = {}
    with tempfile.TemporaryDirectory(prefix="goldedge-profile-") as temp:
        root = Path(temp)
        for name, cls in (("reference", ScenarioRun), ("experimental", FastScenarioRun)):
            clear_caches()
            start = time.perf_counter()
            outputs[name], sizes[name] = replay_gzip(dataset, cls, root / (name + "-timed"))
            timings[name] = time.perf_counter() - start
            clear_caches()
            profiler = cProfile.Profile()
            profiler.enable()
            try:
                profiled, _ = replay_gzip(dataset, cls, root / (name + "-profiled"))
            finally:
                profiler.disable()
            check(profiled == outputs[name], "Profiled output mismatch")
            caches[name] = {"rounded": rounded_price.cache_info()._asdict(),
                            "widened": widened_prices.cache_info()._asdict()}
            stream = io.StringIO()
            stats = pstats.Stats(profiler, stream=stream).strip_dirs()
            stats.sort_stats("cumulative").print_stats(top)
            stats.sort_stats("tottime").print_stats(top)
            profiles[name] = stream.getvalue()
        check(outputs["reference"] == outputs["experimental"],
              "Compressed replay equivalence failed")
    return {"status": "synthetic_exact_match", "days": days, "pattern": pattern,
            "quotes": sum(len(q) for _, q in dataset),
            "unprofiled_seconds": timings, "speedup": timings["reference"] / timings["experimental"],
            "compressed_bytes": sizes, "cache_stats": caches, "profiles": profiles,
            "limits": "Single timing per engine; includes gzip output, hashing and metrics, excludes fixture construction, historical loading and inference. Profile overhead excluded from reported timing. Synthetic only."}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--days", type=int, default=5)
    p.add_argument("--ticks-per-trade", type=int, default=10000)
    p.add_argument("--pattern", choices=("repeated", "diverse"), default="diverse")
    p.add_argument("--top", type=int, default=20)
    a = p.parse_args()
    result = run(a.days, a.ticks_per_trade, a.pattern, a.top)
    profiles = result.pop("profiles")
    print(json.dumps(result, indent=2))
    for name, profile in profiles.items():
        print("\n" + name.upper() + "\n" + profile)


if __name__ == "__main__":
    main()
