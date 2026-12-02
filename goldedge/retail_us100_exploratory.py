"""Observed-session US100 replay with the frozen PR #95 direction and bracket."""
from collections import Counter
from datetime import date
from functools import lru_cache
import hashlib
import json

import numpy as np

from . import historical_acquisition as acquisition
from .continuous_full import digest
from .data_qa import require
from .desktop_qualification import RECORDS, checked_records, pick_records
from .execution import Order, Quote
from .hyp002_core import Scenario, scenario_quote
from .qa_sessions import local_to_utc
from .retail_exploratory import INITIAL
from .retail_replay import CachedBracketReplay, closing_demand, midpoint, risk_lots
from .retail_us100_qa import DIVISOR, INVENTORY_SHA, inspect_days

QA_REPORT_SHA = "f9e459c7a146469ed51d9ee1e0f734dce334a7f3a65fff470c4023cf564ab843"
SCENARIOS = {"base": Scenario(1, 250, .25, .50),
             "stress": Scenario(2, 500, .50, 1.)}
ARMS = ("demand", "long", "opening")
HALF_HOUR = 1_800_000
TIME_EXIT = 3_540_000
HOUR = 3_600_000


def quote(record):
    return Quote(int(record["ms"]), int(record["bid"]) / DIVISOR,
                 int(record["ask"]) / DIVISOR)


def anchor(records, clock):
    i = int(np.searchsorted(records["ms"], clock))
    for row in reversed(records[:i]):
        if clock - int(row["ms"]) > 10_000:
            break
        if row["ask"] > row["bid"]:
            return quote(row)
    return None


def opening_sign(records):
    first, last = anchor(records, HALF_HOUR), anchor(records, HOUR)
    if first is None or last is None:
        return None
    change = midpoint(last) - midpoint(first)
    return (change > 0) - (change < 0)


def placebo_clocks(records):
    if anchor(records, HALF_HOUR) is None:
        return False
    mask = ((records["ms"] >= TIME_EXIT + 500) & (records["ms"] <= TIME_EXIT + 30_000)
            & (records["ask"] > records["bid"]))
    return bool(mask.any())


def replay_day(records, directions, distance, lots, scenario):
    replays = {}
    for direction in set(directions) - {0, None}:
        spec = Order(HALF_HOUR, direction, lots, 1., TIME_EXIT - HALF_HOUR,
                     scenario.latency_ms, scenario.latency_ms, 30_000,
                     scenario.slippage, scenario.fee, stop_distance=distance, tick_size=.01)
        replays[direction] = CachedBracketReplay(spec, TIME_EXIT, allow_ties=True)
    active = list(replays.values())
    i = int(np.searchsorted(records["ms"], HALF_HOUR + scenario.latency_ms))
    for row in records[i:]:
        if row["ask"] <= row["bid"]:
            continue
        q = scenario_quote(quote(row), scenario)
        for replay in active[:]:
            replay.step(q)
            if replay.exit is not None or replay.expired:
                active.remove(replay)
        if not active:
            break
    return {direction: replay.snapshot(HOUR) for direction, replay in replays.items()}


def analyze(root, qualification):
    inventory = root / "qa" / "desktop-qualification-20261202T211757Z" / "us100-inventory.json"
    require(digest(inventory) == INVENTORY_SHA, "Original archive inventory changed")
    require(digest(qualification / "report.json") == QA_REPORT_SHA, "QA report changed")
    unresolved = {(row["date"], row["hour_utc"])
                  for row in json.loads(inventory.read_text(encoding="utf-8"))["unresolved"]}
    scheduled = {(row["date"], row["hour_utc"])
                 for row in acquisition.intervals_for("us100")}
    tape_hash = hashlib.sha256()

    @lru_cache(maxsize=3)
    def load(day, hour_ny):
        clock = local_to_utc(day, hour_ny)
        key = (clock.date().isoformat(), clock.hour)
        if key not in scheduled or key in unresolved:
            require(hour_ny != 15 or key in scheduled, "Late hour not scheduled")
            return np.empty(0, dtype=RECORDS)
        interval = acquisition.interval("US100", *key)
        raw, _ = pick_records(root / "us100", interval)
        require(raw is not None, f"Previously verified hour missing: {interval['id']}")
        tape_hash.update(interval["id"].encode() + b"\0" + hashlib.sha256(raw).digest())
        return checked_records(raw, interval)

    labels = [f"{arm}_{cost}" for cost in SCENARIOS for arm in ARMS]
    labels += ["demand_base_stable10", "demand_stress_stable10", "flat"]
    paths = {label: [] for label in labels}
    balances = dict.fromkeys(labels, INITIAL)
    counts = Counter()
    comparators = {f"{arm}_{cost}": {"days": 0, "primary_net_usd": 0., "control_net_usd": 0.}
                   for cost in SCENARIOS for arm in ARMS[1:]}
    trades, days = [], []
    for qa in inspect_days(lambda day: load(day, 15)):
        day = qa["day"]
        saved = json.loads((qualification / f"{day}.json").read_text(encoding="utf-8"))
        require(qa == saved, f"Frozen QA row differs on {day}")
        row = dict(qa)
        days.append(row)
        if not qa.get("clock_and_range_ready"):
            counts[qa["session"] + "_outside_cohort"] += 1
            continue
        counts["cohort"] += 1
        parsed = date.fromisoformat(day)
        records = load(parsed, 15)
        prior_day = date.fromisoformat(qa["prior_session"])
        previous = anchor(load(prior_day, 15), HOUR)
        current = anchor(records, HALF_HOUR)
        require(current is not None and previous is not None, "Missing admitted anchors")
        utc_hour_ms = int(local_to_utc(parsed, 15).timestamp() * 1000)
        close_clock = int(local_to_utc(prior_day, 16).timestamp() * 1000)
        decision = utc_hour_ms + HALF_HOUR
        previous = Quote(close_clock - (HOUR - previous.ts), previous.bid, previous.ask)
        current = Quote(decision - (HALF_HOUR - current.ts), current.bid, current.ask)
        distance = qa["prior_median_range_points"]
        signal = closing_demand(decision, current, close_clock, previous, [distance] * 20)
        opening = opening_sign(load(parsed, 9))
        earlier = placebo_clocks(load(parsed, 14))
        delta = float(midpoint(current) - midpoint(previous))
        stable = abs(delta) > 10.
        row.update(cash_adjustment_status="unknown", news_status="unknown",
                   signal_reason=signal["reason"], raw_delta_points=delta,
                   stable_under_10_point_shift=stable, opening_direction=opening,
                   earlier_placebo_clocks=earlier)
        counts["opening_clock_available"] += opening is not None
        counts["earlier_placebo_clocks_available"] += earlier
        counts["signal_" + signal["reason"]] += 1
        net = {}
        if signal["direction"]:
            lots = risk_lots(200, distance, 1., .01, .01, 1000., .01, .50, 1.)
            if not lots:
                counts["size_below_minimum"] += 1
            else:
                directions = dict(zip(ARMS, (signal["direction"], 1, opening)))
                for cost, settings in SCENARIOS.items():
                    replays = replay_day(records, directions.values(), distance, lots, settings)
                    for arm, direction in directions.items():
                        label = f"{arm}_{cost}"
                        replay = replays.get(direction)
                        status = replay["status"] if replay else "no_direction"
                        row[label + "_status"] = status
                        counts[label + "_" + status] += 1
                        if status != "closed":
                            continue
                        pnl = replay["net_closed_pnl"]
                        net[label] = pnl
                        balances[label] += pnl
                        entry, exit_ = replay["entry"], replay["exit"]
                        record = {"series": label, "entry_day": day, "exit_day": day,
                                  "direction": direction, "lots": lots, "distance": distance,
                                  "entry_ms": utc_hour_ms + entry[0], "entry_price": entry[1],
                                  "exit_ms": utc_hour_ms + exit_[0], "exit_price": exit_[1],
                                  "exit_reason": replay["exit_reason"], "net_usd": pnl}
                        trades.append(record)
                        if arm == "demand" and stable:
                            subset = label + "_stable10"
                            balances[subset] += pnl
                            trades.append(dict(record, series=subset))
                    for arm in ARMS[1:]:
                        label = f"{arm}_{cost}"
                        primary = f"demand_{cost}"
                        if label in net and primary in net:
                            match = comparators[label]
                            match["days"] += 1
                            match["primary_net_usd"] += net[primary]
                            match["control_net_usd"] += net[label]
        for label, path in paths.items():
            path.append((day, balances[label]))
    require(counts["cohort"] == 1585, "Admitted session count changed")
    for match in comparators.values():
        match["uplift_usd"] = match["primary_net_usd"] - match["control_net_usd"]
    return {"qa_report_sha256": QA_REPORT_SHA, "inventory_sha256": INVENTORY_SHA,
            "tape_sha256": tape_hash.hexdigest(), "counts": counts,
            "common_closed_sessions": comparators}, days, trades, paths
