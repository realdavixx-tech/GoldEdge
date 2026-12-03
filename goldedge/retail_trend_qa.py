"""Gold trend boundary and reset diagnostics using only discovery timestamps."""
import argparse
from bisect import bisect_left
from collections import Counter
from datetime import datetime, time as clock, timedelta
import csv
import json
from pathlib import Path
import time
from types import SimpleNamespace

from . import ledger
from .continuous_full import DAYS, digest, write_json
from .data_qa import SOURCE_ID, require
from .hyp002_runner import MANIFEST_SHA
from .hyp_cov import stamps_for_day
from .protocol import PRAGUE
from .qa_sessions import local_to_utc

PLAN = ledger.ROOT / "experiments" / "retail-gold-trend-qa-001.json"
COVERAGE_ID = "00e33029-db28-4f07-857d-2a5e73e3357a"
COVERAGE_SHA = "dc60c23408e2ee38d105fbf6c99aff63b96e63f6f7c4630c6d9739f245da71c5"


def quote_ages(stamps, boundary):
    i = bisect_left(stamps, boundary)
    return (boundary - stamps[i - 1] if i else None,
            stamps[i] - boundary if i < len(stamps) else None)


def fresh(age):
    return age is not None and age <= 10_000


def audit_rows(archive, source):
    previous_tick, pending = None, []
    for day in DAYS:
        status, stamps, _ = stamps_for_day(archive, day, source=source)
        if stamps:
            for record, reset in pending:
                record["prague_next_wait_ms"] = stamps[0] - reset
                yield record
            pending.clear()
        row = dict(day=str(day), status=status, bar_prior_age_ms=None,
                   bar_next_wait_ms=None)
        if day.weekday() < 5:
            anchor = local_to_utc(day, 10) + timedelta(minutes=30)
            row["bar_prior_age_ms"], row["bar_next_wait_ms"] = quote_ages(
                stamps, int(anchor.timestamp() * 1000))
        local_reset = datetime.combine(day + timedelta(days=1), clock(), PRAGUE)
        reset = int(local_reset.timestamp() * 1000)
        prior_age, next_wait = quote_ages(stamps, reset)
        if prior_age is None and previous_tick is not None:
            prior_age = reset - previous_tick
        row.update(prague_reset=local_reset.isoformat(), prague_prior_age_ms=prior_age,
                   prague_next_wait_ms=next_wait)
        if next_wait is None:
            pending.append((row, reset))
        else:
            yield row
        if stamps:
            previous_tick = stamps[-1]
    for row, _ in pending:
        yield row


def gap_counts(coverage):
    result = Counter()
    for key in ("intraday_inventory", "cross_day_inventory"):
        for gap in coverage[key]:
            if gap["seconds"] <= 60:
                continue
            result[key + "_over_60s"] += 1
            residual = gap["outside_reference_schedule_seconds"]
            result[key + "_residual_open_over_60s"] += residual > 60
            overlap = gap["reference_schedule_overlap_seconds"]
            if overlap.get("regular_weekend_candidate", 0):
                result["weekend_candidate_gaps"] += 1
                result["weekend_candidates_with_residual_over_60s"] += residual > 60
    result["missing_days_with_reference_open_seconds"] = (
        coverage["missing_days_with_reference_open_seconds"])
    return result


def run(archive_root, output):
    if (output / "registry.sqlite3").exists():
        raise ValueError("Historical output registry: preserve this run; do not rerun")
    source = archive_root / "data-cont-002" / "results" / SOURCE_ID
    manifest_path = source / "manifest.json"
    coverage_path = archive_root / "data-qa-001" / "results" / COVERAGE_ID / "report.json"
    require(digest(manifest_path) == MANIFEST_SHA, "Original archive manifest changed")
    require(digest(coverage_path) == COVERAGE_SHA, "Original coverage report changed")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    rows = {datetime.fromisoformat(row["date"]).date(): row for row in manifest["rows"]}
    require(tuple(rows) == DAYS, "Archive calendar changed")
    coverage = json.loads(coverage_path.read_text(encoding="utf-8"))
    output.mkdir(parents=True, exist_ok=True)
    with (output / "attempt.lock").open("x", encoding="utf-8"):
        pass
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    fingerprint = {"plan_sha256": digest(PLAN), "code_sha256": ledger.code_hash(),
                   "manifest_sha256": MANIFEST_SHA, "coverage_sha256": COVERAGE_SHA}
    registry = ledger.DB
    ledger.register(plan, registry)
    attempt = ledger.start(plan["id"], fingerprint, registry, once=True)
    started = time.monotonic()
    annual = {year: Counter() for year in range(2015, 2022)}
    by_day = output / "days.csv"
    with by_day.open("x", encoding="utf-8", newline="") as stream:
        writer = None
        for row in audit_rows(SimpleNamespace(rows=rows), source):
            date = datetime.fromisoformat(row["day"]).date()
            group = annual[date.year]
            group["utc_days"] += 1
            group["reset_fresh_prior_quote"] += fresh(row["prague_prior_age_ms"])
            group["reset_missing_next_quote"] += row["prague_next_wait_ms"] is None
            if date.weekday() < 5:
                group["weekday_1030_boundaries"] += 1
                group["weekday_1030_two_sided_fresh"] += (
                    fresh(row["bar_prior_age_ms"]) and fresh(row["bar_next_wait_ms"]))
            if writer is None:
                writer = csv.DictWriter(stream, fieldnames=list(row))
                writer.writeheader()
            writer.writerow(row)
    report = {"id": plan["id"], "attempt": attempt, **fingerprint, "status": "inconclusive",
              "annual": annual, "total": sum(annual.values(), Counter()), "gaps": gap_counts(coverage),
              "days_sha256": digest(by_day), "elapsed_seconds": time.monotonic() - started}
    path = output / "report.json"
    write_json(path, report)
    ledger.finish(attempt, "inconclusive", {"report_sha256": digest(path)}, registry)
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
