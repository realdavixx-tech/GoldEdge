"""BOOK-010 discovery batch runner; historical release is disabled.

Pure synthetic day replay and reporting can be exercised in tests.
No CLI, live trading, validation access or registry mutation in this revision.
"""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from itertools import islice
from dataclasses import asdict, dataclass
from datetime import date
from decimal import Decimal
from hashlib import sha256
import json
import os
from pathlib import Path

from .execution import check
from .price_action import PIP
from .price_action_baseline import AUTHOR, CHART
from .price_action_execution import ExecutionConfig
from .price_action_session import SessionClock, SessionReplay
from .price_action_discovery_data import (
    INVENTORY_SHA256, QA_SHA256, MISSING_DATES, EXPECTED_TICKS,
    weekdays, verify_inventory, load_day, inventory_hash,
)

HISTORICAL_RELEASED = False
PIP_USD = Decimal("10")  # proposed one-lot common fixed exposure, not advice
ZERO = Decimal("0")


@dataclass(frozen=True)
class Variant:
    name: str
    family: str
    config: ExecutionConfig
    chart_policy: str = "all_updates"


def variants():
    """Fourteen prespecified exploratory comparisons, not released."""
    out = []
    for family in ("DD", "FB"):
        for name, overlay, slip, latency, emergency, gap, policy in (
            ("primary", "BV010-X02", 1, 100, 50, 60000, "all_updates"),
            ("fixed", "BV010-X00", 1, 100, 50, 60000, "all_updates"),
            ("initial", "BV010-X01", 1, 100, 50, 60000, "all_updates"),
            ("conservative", "BV010-X02", 3, 250, 100, 60000, "all_updates"),
            ("stress", "BV010-X02", 5, 500, 250, 60000, "all_updates"),
            ("gap120", "BV010-X02", 1, 100, 50, 120000, "all_updates"),
            ("price_changes", "BV010-X02", 1, 100, 50, 60000, "price_changes"),
        ):
            out.append(Variant(
                f"{family}-{name}", family,
                ExecutionConfig(
                    entry_latency_ms=latency, exit_latency_ms=latency,
                    emergency_latency_ms=emergency, entry_window_ms=5000,
                    slippage_pipettes=slip, commission_per_side_pips=Decimal("0.25"),
                    overlay=overlay, max_gap_ms=gap,
                    target_trade_through_pipettes=1,
                ),
                policy,
            ))
    return tuple(out)


class AccountedReplay(SessionReplay):
    """Mark observed equity on every raw event, including entry and exit.

    While open, mark hypothetical adverse-side market liquidation inclusive
    of both commissions. At actual close use realized net P&L. Censored
    exposure makes the path incomplete; marks afterwards are conditional
    on the known ledger only and never establish a complete equity path.
    """

    def __init__(self, variant, clock):
        super().__init__(variant.config, clock, variant.family,
                         variant.chart_policy)
        self.realized = ZERO
        self.peak = ZERO
        self.trough = ZERO
        self.max_drawdown = ZERO
        self.segment_first_ms = None
        self.segment_events = 0
        self.context_ready_events = 0
        self.signal_counts = Counter()
        self.fb_rejection_reasons = Counter()
        self.last_mark = ZERO

    def step(self, quote, seq):
        reset = self.previous_raw is None or self.signals.gap_before(quote)
        old_chart, old_trades = self.chart_events, len(self.trades)
        event = super().step(quote, seq)
        if reset:
            self.segment_first_ms = quote.ts
            self.segment_events = 0
        self.segment_events += self.chart_events-old_chart
        if (
            self.chart_events > old_chart
            and self.clock.entry_start_ms <= quote.ts < self.clock.entry_end_ms
            and quote.ts-self.segment_first_ms >= CHART["context_minutes"]*60000
            and self.segment_events >= AUTHOR["event_count"]*CHART["warmup_bars"]
        ):
            self.context_ready_events += 1
        if self.family == "DD" and event.dd is not None:
            self.signal_counts[event.dd.candidate.strategy_id] += 1
        if self.family == "FB" and event.fb is not None:
            if event.fb.accepted:
                self.signal_counts[event.fb.strategy_id] += 1
            else:
                self.fb_rejection_reasons.update(event.fb.reasons)
                self.signal_counts["rejected"] += 1
        for trade in self.trades[old_trades:]:
            self.realized += trade.net_pips
        mark = self.realized
        if self.position is not None:
            m = self.position
            liquidation = self.market_price(quote, -m.direction)
            mark += (
                m.direction*(liquidation-m.fill_price)/PIP
                - 2*self.config.commission_per_side_pips
            )
        self.last_mark = mark
        self.peak = max(self.peak, mark)
        self.trough = min(self.trough, mark)
        self.max_drawdown = max(self.max_drawdown, self.peak-mark)
        return event


def comparator(replay, trade, quotes, direction):
    """Ex-post same interval/quantity market comparator, not a live rule."""
    entry = quotes[trade.entry_seq]
    exit = quotes[trade.exit_seq]
    check(entry.ts == trade.entry_ms and exit.ts == trade.exit_ms,
          "Trade clock/quote mismatch")
    gross = direction*(
        replay.market_price(exit, -direction)
        - replay.market_price(entry, direction)
    )/PIP
    return gross-2*replay.config.commission_per_side_pips


def day_record(day, variant, quotes, clock=None):
    """Process all events in order; no future-derived day eligibility."""
    clock = clock or SessionClock.london_discovery(day)
    replay = AccountedReplay(variant, clock)
    for seq, quote in enumerate(quotes):
        replay.step(quote, seq)
    result = replay.finish()
    late = any(
        t.reason == "session_exit" and t.exit_ms-clock.exit_ms > 5000
        for t in result.trades
    )
    if not result.raw_events:
        status = "missing"
    elif not result.complete_accounting or late:
        status = "incomplete"
    elif replay.context_ready_events == 0:
        status = "insufficient_context"
    else:
        status = "observed_complete"
    complete = status == "observed_complete"
    long_net = sum((comparator(replay, t, quotes, 1)
                    for t in result.trades), ZERO)
    reverse_net = sum((comparator(replay, t, quotes, -t.intent.direction)
                       for t in result.trades), ZERO)
    wins = sum(t.net_pips > 0 for t in result.trades)
    losses = sum(t.net_pips < 0 for t in result.trades)
    # Keep known outcomes even when full day P&L cannot be established.
    return {
        "date": day.isoformat(),
        "variant": variant.name,
        "status": status,
        "context_ready_events": replay.context_ready_events,
        "late_session_exit": late,
        "observed_closed_net_pips": replay.realized,
        "observed_peak_pips": replay.peak,
        "observed_trough_pips": replay.trough,
        "observed_max_drawdown_pips": replay.max_drawdown,
        "observed_last_mark_pips": replay.last_mark,
        "net_usd": replay.realized*PIP_USD if complete else None,
        "long_matched_usd": long_net*PIP_USD if complete else None,
        "reverse_matched_usd": reverse_net*PIP_USD if complete else None,
        "flat_usd": ZERO if complete else None,
        "closed_trades": len(result.trades),
        "wins": wins, "losses": losses,
        "gross_pips": sum((t.gross_pips for t in result.trades), ZERO),
        "commission_pips": sum((t.commission_pips for t in result.trades), ZERO),
        "holding_ms": sum(t.exit_ms-t.entry_ms for t in result.trades),
        "signal_counts": dict(replay.signal_counts),
        "fb_rejection_reasons": dict(replay.fb_rejection_reasons),
        "ignored_entries": [asdict(x) for x in replay.ignored_entries],
        "entry_invalidations": {str(k): asdict(v)
                                for k, v in replay.entry_invalidations.items()},
        "emergency_events": {str(k): asdict(v)
                             for k, v in replay.emergency_events.items()},
        "gap_log": replay.signals.gap_log,
        "gate_log": [asdict(x) for x in replay.signals.gate_log],
        "session": asdict(result),
    }


def summarize(records):
    """Conditional observed results; never impute incomplete days."""
    status = Counter(r["status"] for r in records)
    complete = [r for r in records if r["status"] == "observed_complete"]
    total = sum((r["net_usd"] for r in complete), ZERO)
    matched = sum((r["long_matched_usd"] for r in complete), ZERO)
    reversed_total = sum((r["reverse_matched_usd"] for r in complete), ZERO)
    trade_count = sum(r["closed_trades"] for r in complete)
    wins = sum(r["wins"] for r in complete)
    losses = sum(r["losses"] for r in complete)
    balance = peak = max_dd = ZERO
    for r in complete:
        low = balance+r["observed_trough_pips"]*PIP_USD
        high = balance+r["observed_peak_pips"]*PIP_USD
        max_dd = max(max_dd, peak-low,
                     r["observed_max_drawdown_pips"]*PIP_USD)
        peak = max(peak, high)
        balance += r["net_usd"]
    return {
        "days": len(records), "status_counts": dict(status),
        "complete_day_count": len(complete),
        "observed_closed_trades_all_days": sum(r["closed_trades"] for r in records),
        "complete_day_trades": trade_count,
        "complete_day_wins": wins, "complete_day_losses": losses,
        "complete_day_net_usd": total,
        "complete_day_matched_long_usd": matched,
        "complete_day_matched_reverse_usd": reversed_total,
        "complete_day_excess_vs_long_usd": total-matched,
        "complete_day_net_per_trade_usd": total/trade_count if trade_count else None,
        "complete_day_mean_usd": total/len(complete) if complete else None,
        "complete_day_profit_factor": (
            sum((t["net_pips"] for r in complete for t in r["session"]["trades"]
                 if t["net_pips"] > 0), ZERO)
            / -sum((t["net_pips"] for r in complete for t in r["session"]["trades"]
                    if t["net_pips"] < 0), ZERO)
            if losses else None
        ),
        "conditional_observed_drawdown_usd": max_dd if complete else None,
        "full_path_complete": len(complete) == len(records),
        "promotion_allowed": False,
    }


def screen_family(by_variant, family):
    """Prespecified descriptive triage, never a statistical acceptance."""
    names = [family+"-"+suffix for suffix in
             ("primary", "conservative", "stress")]
    tables = [{r["date"]: r for r in by_variant[name]} for name in names]
    days = sorted(set.intersection(*(set(t) for t in tables)))
    common = [d for d in days if all(
        t[d]["status"] == "observed_complete" for t in tables
    )]
    primary, conservative, stress = (
        [t[d] for d in common] for t in tables
    )
    net = lambda rows: sum((r["net_usd"] for r in rows), ZERO)
    trade_count = sum(r["closed_trades"] for r in primary)
    active = sum(r["closed_trades"] > 0 for r in primary)
    expectancy = net(primary)/trade_count if trade_count else None
    above_long = net(primary)-sum((r["long_matched_usd"] for r in primary), ZERO)
    years = {
        str(y): net([r for r in primary if r["date"].startswith(str(y))])
        for y in range(2015, 2022)
    }
    coverage = Decimal(len(common))/len(days) if days else ZERO
    yearly_coverage = {}
    for y in years:
        n = sum(d.startswith(y) for d in days)
        yearly_coverage[y] = (
            Decimal(sum(d.startswith(y) for d in common))/n if n else ZERO
        )
    checks = {
        "common_coverage": coverage >= Decimal("0.90"),
        "annual_coverage": all(v >= Decimal("0.70")
                               for v in yearly_coverage.values()),
        "sample": trade_count >= 100 and active >= 50,
        "economic_hurdle": expectancy is not None and expectancy >= Decimal("5"),
        "absolute_net": net(primary) > 0,
        "excess_vs_matched_long": above_long > 0,
        "positive_years": sum(v > 0 for v in years.values()) >= 4,
        "conservative_net": net(conservative) > 0,
        "stress_net": net(stress) > 0,
    }
    if not (checks["common_coverage"] and checks["annual_coverage"] and checks["sample"]):
        status = "insufficient_evidence"
    elif all(checks.values()):
        status = "interesting_for_followup"
    else:
        status = "no_priority"
    return {
        "family": family, "status": status, "checks": checks,
        "common_days": len(common), "common_coverage": coverage,
        "annual_common_coverage": yearly_coverage,
        "primary_trades": trade_count, "primary_active_days": active,
        "primary_net_usd": net(primary),
        "primary_net_per_trade_usd": expectancy,
        "primary_excess_vs_long_usd": above_long,
        "conservative_net_usd": net(conservative),
        "stress_net_usd": net(stress), "annual_primary_net_usd": years,
        "promotion_allowed": False,
    }


def encode(data):
    return json.dumps(data, sort_keys=True, allow_nan=False,
                      default=lambda obj: str(obj) if isinstance(obj, Decimal)
                      else _unsupported(obj), separators=(",", ":"))+"\n"


def _unsupported(obj):
    raise TypeError(f"Unsupported evidence type: {type(obj)}")


def write_new(path, data):
    """Exclusive durable evidence; a failed batch never overwrites a run."""
    payload = encode(data).encode("utf-8")
    with path.open("xb") as f:
        f.write(payload)
        f.flush()
        os.fsync(f.fileno())
    return sha256(payload).hexdigest()


def run_discovery(root, run_name):
    # This gate precedes all file reads and side effects. A subsequent
    # reviewed release must bind code, inputs, plan, registry and attempt.
    if HISTORICAL_RELEASED is not True:
        raise RuntimeError("Historical BOOK-010 execution is not released")
    # Deliberately fail closed even if a single flag is edited.
    raise RuntimeError("Registry-bound frozen release not implemented")


def _evaluate_quotes(day, quotes):
    return [day_record(day, v, quotes) for v in variants()]


def _day_task(task):
    root, day, entry = task
    quotes = load_day(root, entry) if entry is not None else ()
    return day, _evaluate_quotes(day, quotes)


def ordered_day_results(tasks, workers):
    """Bound in-flight evidence; only the parent writes ordered files."""
    check(type(workers) is int and 1 <= workers <= 16,
          "Unqualified worker count")
    if workers == 1:
        yield from map(_day_task, tasks)
        return
    # Polars may already have initialized native threads in the parent.
    # Forking that state can deadlock on Linux; match Windows spawn.
    with ProcessPoolExecutor(max_workers=workers,
                             mp_context=get_context("spawn")) as pool:
        it = iter(tasks)
        while True:
            batch = tuple(islice(it, 2*workers))
            if not batch:
                break
            yield from pool.map(_day_task, batch, chunksize=1)


def _batch_replay(root, output, entries, workers=16):
    """Internal orchestration for a future approved release.

    Caller must verify inventory, reserve a unique run directory, register
    the immutable plan/attempt and enforce approval before invocation.
    """
    by_day = {e.day: e for e in entries}
    check(len(by_day) == len(entries), "Duplicate manifest day")
    check(set(by_day) == set(weekdays())-MISSING_DATES
          and sum(e.ticks for e in entries) == EXPECTED_TICKS
          and inventory_hash(sorted(entries, key=lambda e: e.day)) == INVENTORY_SHA256,
          "Incorrect frozen input inventory")
    matrix = variants()
    by_variant = {v.name: [] for v in matrix}
    day_hashes = []
    parity = {v.name: Counter() for v in matrix}
    tasks = ((root, day, by_day.get(day)) for day in weekdays())
    for day, records in ordered_day_results(tasks, workers):
        check([r["variant"] for r in records] == [v.name for v in matrix]
              and all(r["date"] == day.isoformat() for r in records),
              "Worker evidence identity mismatch")
        for record in records:
            name = record["variant"]
            by_variant[name].append(record)
            parity[name]["raw_events"] += record["session"]["raw_events"]
            parity[name]["chart_events"] += record["session"]["chart_events"]
            parity[name]["context_ready_events"] += record["context_ready_events"]
            parity[name]["missing_days"] += int(record["status"] == "missing")
        digest = write_new(output/f"{day.isoformat()}.json", records)
        day_hashes.append((day.isoformat(), digest))
        if len(day_hashes) % 100 == 0 or len(day_hashes) == 1827:
            print(f"Completed {len(day_hashes)}/1827 days", flush=True)
        # Keep a lean summary ledger rather than retaining all audit objects.
        for v in matrix:
            r = by_variant[v.name][-1]
            r["session"] = {"trades": [
                {"net_pips": t["net_pips"]} for t in r["session"]["trades"]
            ]}
            for k in ("gate_log", "gap_log", "ignored_entries",
                      "entry_invalidations", "emergency_events"):
                r.pop(k, None)
    # Reconcile the actual replay clocks against the separately
    # measured pre-outcome Step 54 diagnostic, not strategy results.
    for v in matrix:
        expected_chart, expected_ready = (
            (24830151, 7943752) if v.chart_policy == "price_changes"
            else (29447816, 9995693) if v.config.max_gap_ms == 120000
            else (29447816, 9990476)
        )
        check(parity[v.name] == {
            "raw_events": EXPECTED_TICKS,
            "chart_events": expected_chart,
            "context_ready_events": expected_ready,
            "missing_days": 11,
        }, "Replay/QA clock mismatch: "+v.name)
    summary = {
        "input_sha256": INVENTORY_SHA256, "qa_sha256": QA_SHA256,
        "clock_parity": {k: dict(v) for k, v in parity.items()},
        "day_files": day_hashes,
        "workers": workers,
        "matrix": [asdict(v) for v in matrix],
        "results": {k: summarize(v) for k, v in by_variant.items()},
        "annual": {k: {str(y): summarize([r for r in v
                                          if r["date"].startswith(str(y))])
                       for y in range(2015, 2022)}
                   for k, v in by_variant.items()},
        "descriptive_triage": {f: screen_family(by_variant, f)
                               for f in ("DD", "FB")},
        "scope": "exploratory; no confirmation or promotion",
    }
    write_new(output/"summary.json", summary)
    return summary
