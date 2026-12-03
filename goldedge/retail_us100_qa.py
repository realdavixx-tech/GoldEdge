"""US100 cash-close input qualification for PR #95, without directional returns."""
import argparse
from collections import Counter, deque
from datetime import date, timedelta
import json
import os
from pathlib import Path
from statistics import median
import time

import numpy as np

from . import historical_acquisition as acquisition, ledger
from .continuous_full import DAYS, digest, write_json
from .data_qa import require
from .desktop_qualification import checked_records, pick_records
from .qa_sessions import holiday_name, local_to_utc, nth_weekday

PLAN = ledger.ROOT / "experiments" / "retail-us100-cash-qa-001.json"
INVENTORY_SHA = "164b93c182d3d7fc49d013087038ab4185256f50c5df87cb1ff6dabf7dfd40ca"
GOOD_FRIDAY = {2015: (4, 3), 2016: (3, 25), 2017: (4, 14), 2018: (3, 30),
               2019: (4, 19), 2020: (4, 10), 2021: (4, 2)}
EARLY_JULY = {date(2017, 7, 3), date(2018, 7, 3), date(2019, 7, 3)}
DIVISOR = acquisition.MARKETS["US100"]["price_divisor"]


def session(day):
    """Scheduled Nasdaq equities cash session for a discovery date."""
    year = day.year
    require(year in GOOD_FRIDAY, "Date outside discovery calendar")
    new_year = date(year, 1, 1)
    if new_year.weekday() == 6:
        new_year += timedelta(days=1)
    christmas = date(year, 12, 25)
    observed_christmas = christmas + timedelta(
        days={5: -1, 6: 1}.get(christmas.weekday(), 0))
    if (day.weekday() >= 5 or holiday_name(day)
            or day in {new_year, observed_christmas, date(year, *GOOD_FRIDAY[year]),
                       date(2018, 12, 5)}):
        return "closed"
    if (day in EARLY_JULY or day == nth_weekday(year, 11, 3, 4) + timedelta(days=1)
            or (day.month == 12 and day.day == 24)):
        return "early"
    return "full"


def close_inputs(records):
    """Summarize valid quotes with millisecond offsets from 15:00 New York."""
    records = records[records["ask"] > records["bid"]]
    stamp = records["ms"]
    split = int(np.searchsorted(stamp, 1_800_000))
    decision_age = 1_800_000 - int(stamp[split - 1]) if split else None
    close_age = 3_600_000 - int(stamp[-1]) if len(stamp) else None
    candidate = int(np.searchsorted(stamp, 3_540_500))
    exit_delay = int(stamp[candidate]) - 3_540_000 if candidate < len(stamp) else None
    half_hour = records[split:]
    value = None
    if (len(half_hour) and stamp[split] <= 1_810_000 and close_age <= 10_000
            and not np.any(np.diff(stamp[split:]) > 60_000)):
        midpoint_twice = half_hour["bid"].astype("int64") + half_hour["ask"]
        span = int(midpoint_twice.max() - midpoint_twice.min())
        if span > 0:
            value = span / (2 * DIVISOR)
    return {"decision_age_ms": decision_age, "close_age_ms": close_age,
            "exit_delay_ms": exit_delay, "range_points": value}


def fresh(age):
    return age is not None and 0 < age <= 10_000


def inspect_days(load_hour):
    ranges = deque(maxlen=20)
    previous_session = None
    for day in DAYS:
        if day.weekday() >= 5:
            continue
        state = session(day)
        row = {"day": str(day), "session": state}
        if state == "full":
            records = load_hour(day)
            row.update(close_inputs(records))
            row["source_hour_present"] = bool(len(records))
            row["prior_session"] = previous_session["day"] if previous_session else None
            row["prior_close_available"] = bool(
                previous_session and previous_session["session"] == "full"
                and fresh(previous_session["close_age_ms"]))
            row["prior_median_range_points"] = (
                median(ranges) if len(ranges) == 20 and None not in ranges else None)
            row["clock_and_range_ready"] = (
                fresh(row["decision_age_ms"]) and row["prior_close_available"]
                and row["range_points"] is not None and row["prior_median_range_points"] is not None
                and row["exit_delay_ms"] is not None and row["exit_delay_ms"] <= 30_000)
            ranges.append(row["range_points"])
        if state != "closed":
            previous_session = row
        yield row


def run(archive_root, output):
    if (output / "registry.sqlite3").exists():
        raise ValueError("Historical output registry: preserve this run; do not rerun")
    inventory = (archive_root / "qa" / "desktop-qualification-20261202T211757Z"
                 / "us100-inventory.json")
    require(digest(inventory) == INVENTORY_SHA, "Original archive inventory changed")
    unresolved = {(row["date"], row["hour_utc"])
                  for row in json.loads(inventory.read_text(encoding="utf-8"))["unresolved"]}
    scheduled = {(row["date"], row["hour_utc"])
                 for row in acquisition.intervals_for("us100")}

    def load_hour(day):
        clock = local_to_utc(day, 15)
        key = (clock.date().isoformat(), clock.hour)
        require(key in scheduled, "Requested hour outside frozen source schedule")
        if key in unresolved:
            from .desktop_qualification import RECORDS
            return np.empty(0, dtype=RECORDS)
        hour = acquisition.interval("US100", *key)
        raw, _ = pick_records(archive_root / "us100", hour)
        require(raw is not None, f"Previously verified hour missing: {hour['id']}")
        return checked_records(raw, hour)

    output.mkdir(parents=True, exist_ok=True)
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    fingerprint = {"plan_sha256": digest(PLAN), "code_sha256": ledger.code_hash(),
                   "inventory_sha256": INVENTORY_SHA}
    registry = ledger.DB
    # An exclusive attempt claim prevents concurrent reports in the same directory.
    with (output / "attempt.lock").open("x", encoding="utf-8") as lock:
        lock.write(str(os.getpid()))
    ledger.register(plan, registry)
    attempt = ledger.start(plan["id"], fingerprint, registry, once=True)
    started = time.monotonic()
    annual = {year: Counter() for year in range(2015, 2022)}
    for row in inspect_days(load_hour):
        group = annual[int(row["day"][:4])]
        group[row["session"]] += 1
        if row["session"] == "full":
            group["verified_hours"] += row["source_hour_present"]
            group["decision_available"] += fresh(row["decision_age_ms"])
            group["same_day_close_available"] += fresh(row["close_age_ms"])
            group["prior_close_available"] += row["prior_close_available"]
            group["range_available"] += row["range_points"] is not None
            group["prior_20_ranges_available"] += row["prior_median_range_points"] is not None
            group["clock_and_range_ready"] += row["clock_and_range_ready"]
        write_json(output / f"{row['day']}.json", row)
    report = {"id": plan["id"], "attempt": attempt, **fingerprint, "status": "inconclusive",
              "annual": annual, "total": sum(annual.values(), Counter()),
              "elapsed_seconds": time.monotonic() - started}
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
