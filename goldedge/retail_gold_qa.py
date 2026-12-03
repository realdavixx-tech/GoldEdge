"""Registered PR #95 gold recovery opportunity audit, without trade outcomes."""
import argparse
from collections import Counter
import csv
from datetime import date
import json
from pathlib import Path
import sqlite3
import time

from . import ledger
from .continuous_full import DAYS, digest, write_json
from .data_qa import SOURCE_ID, require
from .discovery_replay import decode_day
from .execution import Quote
from .hyp002_runner import MANIFEST_SHA
from .orb_cov import clocks
from .retail_replay import WithdrawalFormation

PLAN = ledger.ROOT / "experiments" / "retail-gold-recovery-qa-001.json"
TIMING_ID = "7b5422b4-aeeb-4acc-ac64-ba9cad76fcaa"
TIMING_SHA = "b885aabba366a296d3142458d5c6d7ab230608ce9d935b62548e25a9fe29fcc2"
WEEKDAYS = tuple(day for day in DAYS if day.weekday() < 5)


def audit_day(day, source, manifest, timing):
    (start, decision, _, _), closed = clocks(day)
    require(timing["reference_closed"] == str(closed), "Reference calendar changed")
    require(timing["archive_status"] == manifest["status"], "Archive status changed")
    if closed:
        return "reference_closed", 0, 0
    formation = WithdrawalFormation(start, decision)
    ticks = 0
    if manifest["status"] == "saved":
        path = source / str(day.year) / str(day) / "ticks.parquet"
        # Validates immutable archive bytes and schema before exposing formation quotes.
        frame = decode_day(day, manifest, path.read_bytes())
        import polars as pl
        quotes = frame.filter((pl.col("ts") >= start) & (pl.col("ts") < decision))
        for ts, bid, ask in quotes.iter_rows():
            formation.observe(Quote(ts, bid, ask))
        ticks = quotes.height
    result = formation.seal()
    reason = result["reason"]
    expected = {"empty_formation": "empty_range", "stale_formation": "stale_range",
                "formation_gap": "range_gap"}.get(reason, "range_ready")
    require(timing["range_10s"] == expected, f"Timing reconciliation failed on {day}")
    return reason, result["direction"], ticks


def summarize(rows):
    annual = {year: Counter() for year in range(2015, 2022)}
    for day, reason, direction, ticks in rows:
        group = annual[date.fromisoformat(day).year]
        group["weekdays"] += 1
        group["formation_ticks"] += ticks
        group[reason] += 1
        group["long"] += direction == 1
        group["short"] += direction == -1
    total = sum(annual.values(), Counter())
    return {
        "annual": {year: dict(group) for year, group in annual.items()},
        "total": dict(total),
        "count_gate_passed": (total["signal"] >= 200 and total["long"] >= 50
                              and total["short"] >= 50
                              and all(group["signal"] for group in annual.values())),
    }


def run(archive_root, output):
    if (output / "registry.sqlite3").exists():
        raise ValueError("Historical output registry: preserve this run; do not rerun")
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    plan_id = plan["id"]
    source = archive_root / "data-cont-002" / "results" / SOURCE_ID
    manifest_path = source / "manifest.json"
    timing_path = archive_root / "orb-cov-001" / "results" / TIMING_ID / "days.csv"
    require(digest(manifest_path) == MANIFEST_SHA, "Source manifest changed")
    require(digest(timing_path) == TIMING_SHA, "Timing evidence changed")
    with timing_path.open(encoding="utf-8", newline="") as stream:
        timing = {row["date_ny"]: row for row in csv.DictReader(stream)}
    require(tuple(timing) == tuple(map(str, WEEKDAYS)), "Unexpected timing dates")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    source_days = {row["date"]: row for row in manifest["rows"]}
    require(tuple(source_days) == tuple(map(str, DAYS)), "Unexpected archive dates")

    output.mkdir(parents=True, exist_ok=True)
    registry = ledger.DB
    fingerprint = {"plan_sha256": digest(PLAN), "code_sha256": ledger.code_hash(),
                   "manifest_sha256": MANIFEST_SHA, "timing_sha256": TIMING_SHA,
                   "output": str(output.resolve())}
    started = time.monotonic()
    with sqlite3.connect(output / "checkpoint.sqlite3") as checkpoint:
        checkpoint.executescript("""
            CREATE TABLE IF NOT EXISTS binding (attempt TEXT PRIMARY KEY, fingerprint TEXT);
            CREATE TABLE IF NOT EXISTS days (
                day TEXT PRIMARY KEY, reason TEXT, direction INTEGER, ticks INTEGER);
        """)
        # Serializes concurrent invocations, including checkpoint initialization.
        checkpoint.execute("BEGIN EXCLUSIVE")
        binding = checkpoint.execute("SELECT attempt, fingerprint FROM binding").fetchall()
        identity = json.dumps(fingerprint, sort_keys=True)
        ledger.register(plan, registry)
        history = [row for row in ledger.history(registry) if row["plan"] == plan_id]
        attempts = [row for row in history if row["attempt"]]
        require(len(attempts) <= 1, "Multiple attempts in qualification registry")
        if binding:
            require(len(binding) == 1 and binding[0][1] == identity
                    and attempts and attempts[0]["attempt"] == binding[0][0]
                    and attempts[0]["status"] == "unfinished", "Invalid resume binding")
            attempt = binding[0][0]
        else:
            if attempts:
                require(attempts[0]["status"] == "unfinished"
                        and all(attempts[0]["metadata"].get(key) == value
                                for key, value in fingerprint.items()),
                        "Existing attempt does not match checkpoint")
                attempt = attempts[0]["attempt"]
            else:
                attempt = ledger.start(plan_id, fingerprint, registry, once=True)
            checkpoint.execute("INSERT INTO binding VALUES (?, ?)", (attempt, identity))
        checkpoint.commit()

        for day in WEEKDAYS:
            key = str(day)
            if checkpoint.execute("SELECT 1 FROM days WHERE day=?", (key,)).fetchone():
                continue
            result = audit_day(day, source, source_days[key], timing[key])
            with checkpoint:
                checkpoint.execute("INSERT OR IGNORE INTO days VALUES (?, ?, ?, ?)",
                                   (key, *result))
        checkpoint.execute("BEGIN EXCLUSIVE")
        try:
            rows = checkpoint.execute("SELECT * FROM days ORDER BY day").fetchall()
            require(tuple(row[0] for row in rows) == tuple(timing), "Checkpoint dates differ")
            report = {"id": plan_id, "attempt": attempt, **fingerprint, **summarize(rows),
                      "invocation_seconds": time.monotonic() - started}
            status = "completed" if report["count_gate_passed"] else "inconclusive"
            report["status"] = status
            path = output / "report.json"
            require(not any(row["attempt"] == attempt and row["status"] != "unfinished"
                            for row in ledger.history(registry)), "Attempt already finished")
            write_json(path, report)
            ledger.finish(attempt, status, {"report_sha256": digest(path)}, registry)
        finally:
            checkpoint.commit()
    print(json.dumps(report, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--confirm-authorized", action="store_true", required=True)
    args = parser.parse_args()
    run(args.archive_root.resolve(), args.output.resolve())


if __name__ == "__main__":
    main()
