"""BOOK-010 synthetic obstacle and risk filtering.

Conservative systematic interpretation.
No historical loaders, orders or registry access.
"""
from collections import deque
from dataclasses import dataclass
from decimal import Decimal

from .price_action_baseline import AUTHOR, RANGE, EXEC, SYNTHETIC
from .execution import Quote, check
from .price_action import PIP, signal_pips
from .price_action_context import CONTEXT_MS
from .price_action_engine import (
    SignalEngine,
    GateRequest,
    SignalEvent,
)


@dataclass(frozen=True)
class GateDecision:
    strategy_id: str
    direction: int
    seq: int
    context_seq: int
    path_clear: bool | None
    stop_fit: bool
    spread_pips: Decimal
    projected_entry: Decimal
    projected_risk_pips: Decimal
    obstacles: tuple[int, ...]
    reasons: tuple[str, ...]


def contact_episodes(bars, level, direction):
    """Count independent contacts on a defended level.

    A retreat of three pips separates contacts.
    A decisive breach retires earlier contacts.
    """

    count = 0
    ready = True

    for bar in bars:
        extreme = (
            bar.high if direction == 1
            else bar.low
        )

        distance = direction * (extreme-level)

        if distance > RANGE["level_tolerance_pips"]:
            count = 0
            ready = False

        elif distance <= -RANGE["touch_reset_pips"]:
            ready = True

        elif abs(distance) <= RANGE["level_tolerance_pips"] and ready:
            count += 1
            ready = False

    return count


def defended_obstacles(
    bars, direction, signal_line, entry, target
):
    """Find defended levels in the target corridor."""

    bars = tuple(bars)

    levels = {
        b.high if direction == 1 else b.low
        for b in bars
    }

    result = []

    for level in sorted(levels):
        price = Decimal(level)*PIP

        # Do not classify the signal line itself
        # as an obstacle to its own breakout.
        if abs(level-signal_line) <= RANGE["level_tolerance_pips"]:
            continue

        if direction*(price-entry) < 0:
            continue

        if direction*(target-price) < 0:
            continue

        if contact_episodes(
            bars, level, direction
        ) >= RANGE["touch_episodes_each_side_min"]:
            result.append(level)

    return tuple(result)


def evaluate_gates(
    request,
    quote,
    seq,
    history,
    coverage_start_ms
):
    check(isinstance(request, GateRequest),
          "Invalid gate request")

    check(isinstance(quote, Quote),
          "Invalid quote")

    d = request.direction

    check(type(d) is int and d in (-1, 1),
          "Invalid direction")

    snapshot = request.snapshot

    check(
        type(seq) is int
        and seq >= snapshot.as_of_seq
        and quote.ts >= snapshot.as_of_ms,
        "Noncausal gate evaluation"
    )

    bid = Decimal(str(quote.bid))
    ask = Decimal(str(quote.ask))

    spread = ask-bid
    spread_pips = spread/PIP

    # Synthetic projection only.
    # No calibrated slippage or commission yet.
    rounding_buffer = PIP/2

    at_crossing = (
        seq > snapshot.as_of_seq
        and d * (
            signal_pips(quote)-request.trigger
        ) >= 0
    )

    if at_crossing:
        entry = ask if d == 1 else bid

    else:
        entry = (
            Decimal(request.trigger)*PIP
            + d*(spread/2+rounding_buffer)
        )

    projected_exit = (
        Decimal(request.invalidation)*PIP
        - d*(spread/2+rounding_buffer)
    )

    risk = (
        d*(entry-projected_exit)/PIP
    )

    stop_fit = (
        spread_pips <= EXEC["spread_gate_pips"]
        and 0 < risk <= AUTHOR["emergency_from_fill_pips"]
        and d * (
            request.trigger-request.invalidation
        ) > 0
    )

    target = entry+d*AUTHOR["target_from_fill_pips"]*PIP

    # Use only completed bars preceding the
    # context snapshot's final signal bar.
    cutoff = snapshot.as_of_ms-CONTEXT_MS

    known = tuple(
        bar for bar in history
        if (
            cutoff <= bar.end_ms <= snapshot.as_of_ms
            and bar.end_seq < snapshot.as_of_seq
        )
    )

    coverage_ok = (
        coverage_start_ms is not None
        and coverage_start_ms <= cutoff
        and len(known) >= 2
    )

    obstacles = ()

    if coverage_ok:
        obstacles = defended_obstacles(
            known,
            d,
            request.trigger-d*AUTHOR["entry_break_pips"],
            entry,
            target
        )

    path_clear = (
        not bool(obstacles)
        if coverage_ok else None
    )

    reasons = []

    if not coverage_ok:
        reasons.append("context_coverage_unknown")

    if obstacles:
        reasons.append("defended_obstacle")

    if spread_pips > EXEC["spread_gate_pips"]:
        reasons.append("spread_too_wide")

    if risk > AUTHOR["emergency_from_fill_pips"]:
        reasons.append("projected_risk_overrun")

    if (
        risk <= 0
        or d * (
            request.trigger-request.invalidation
        ) <= 0
    ):
        reasons.append("invalid_stop_geometry")

    return GateDecision(
        strategy_id=request.strategy_id,
        direction=d,
        seq=seq,
        context_seq=snapshot.as_of_seq,
        path_clear=path_clear,
        stop_fit=stop_fit,
        spread_pips=spread_pips,
        projected_entry=entry,
        projected_risk_pips=risk,
        obstacles=obstacles,
        reasons=tuple(reasons),
    )


class FilteredSignalEngine:
    """Connect automatic gates to the existing engine."""

    def __init__(self, max_gap_ms=SYNTHETIC["max_gap_ms"]):
        check(
            type(max_gap_ms) is int and max_gap_ms > 0,
            "Invalid synthetic gap threshold"
        )

        self.max_gap_ms = max_gap_ms
        self.gap_log = []
        self.history = deque()
        self.coverage_start_ms = None

        self.current_quote = None
        self.current_seq = None

        self.gate_log = []

        self.engine = SignalEngine(
            self.provide_gates
        )

    def provide_gates(self, request):
        result = evaluate_gates(
            request,
            self.current_quote,
            self.current_seq,
            self.history,
            self.coverage_start_ms
        )

        self.gate_log.append(result)

        return (
            result.path_clear,
            result.stop_fit
        )

    def gap_before(self, quote):
        return (
            self.current_quote is not None
            and quote.ts-self.current_quote.ts
            > self.max_gap_ms
        )

    def step(self, quote, seq, *, chart_event=True):
        check(type(chart_event) is bool, "Invalid chart event flag")
        check(isinstance(quote, Quote),
              "Invalid quote")

        check(
            type(seq) is int and seq >= 0
            and (
                self.current_seq is None
                or seq > self.current_seq
            ),
            "Noncausal sequence"
        )

        check(
            self.current_quote is None
            or quote.ts >= self.current_quote.ts,
            "Timestamp regression"
        )

        if self.gap_before(quote):
            # The first raw quote after a reset seeds the new chart.
            chart_event = True
            self.gap_log.append((
                self.current_seq,
                self.current_quote.ts,
                seq,
                quote.ts
            ))

            # No partial bars or indicator states
            # survive an invalid data gap.
            self.history.clear()
            self.coverage_start_ms = None

            self.engine = SignalEngine(
                self.provide_gates
            )

        self.current_quote = quote
        self.current_seq = seq

        if self.coverage_start_ms is None:
            self.coverage_start_ms = quote.ts
            chart_event = True

        # All raw events update the execution/gap clock, but only
        # selected chart events update the bar and signal clock.
        if not chart_event:
            return SignalEvent()

        # The existing engine evaluates signals
        # before this event's bar is published
        # to the obstacle history.
        result = self.engine.step(quote, seq)

        history = self.engine.context.history

        if history and history[-1].end_seq == seq:
            closed = history[-1]

            self.history.append(closed)

            cutoff = closed.end_ms-CONTEXT_MS

            while (
                self.history
                and self.history[0].end_ms < cutoff
            ):
                self.history.popleft()

        return result
