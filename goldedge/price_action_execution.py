"""BOOK-010 synthetic execution adapter.

Connects existing signal and structural management
components. P&L is expressed in EURUSD pips.
No historical loaders, broker connections or registry.
"""
from dataclasses import dataclass
from decimal import Decimal

from .price_action_baseline import AUTHOR, MANAGEMENT, EXEC, SYNTHETIC
from .execution import Quote, check
from .price_action import PIP, signal_pips
from .price_action_management import (
    StructuralExit,
    ExitObservation,
    TipUpdate,
    PIPETTE,
    OVERLAYS,
)
from .price_action_filters import FilteredSignalEngine


@dataclass(frozen=True)
class ExecutionConfig:
    entry_latency_ms: int
    exit_latency_ms: int
    entry_window_ms: int
    slippage_pipettes: int
    commission_per_side_pips: Decimal
    overlay: str = MANAGEMENT["main"]
    target_trade_through_pipettes: int = EXEC["synthetic_trade_through_pipettes"]
    max_gap_ms: int = SYNTHETIC["max_gap_ms"]
    emergency_latency_ms: int | None = None

    def __post_init__(self):
        for name in (
            "entry_latency_ms",
            "exit_latency_ms",
            "entry_window_ms",
            "slippage_pipettes",
            "target_trade_through_pipettes",
        ):
            value = getattr(self, name)

            check(
                type(value) is int and value >= 0,
                "Invalid " + name
            )

        check(self.entry_window_ms > 0,
              "Invalid entry window")

        check(
            type(self.max_gap_ms) is int
            and self.max_gap_ms > 0,
            "Invalid gap threshold"
        )

        check(
            self.emergency_latency_ms is None
            or (
                type(self.emergency_latency_ms) is int
                and self.emergency_latency_ms >= 0
            ),
            "Invalid emergency latency"
        )

        fee = Decimal(str(
            self.commission_per_side_pips
        ))

        check(fee.is_finite() and fee >= 0,
              "Invalid commission")

        object.__setattr__(
            self,
            "commission_per_side_pips",
            fee
        )

        check(self.overlay in OVERLAYS,
              "Invalid overlay")


@dataclass(frozen=True)
class EntryIntent:
    strategy_id: str
    observed_labels: tuple[str, ...]
    direction: int
    tip_anchor: int
    trigger: int
    decision_ms: int
    decision_seq: int


@dataclass(frozen=True)
class ExecutionMark:
    ts: int
    seq: int
    chart_price: int
    bid: float
    ask: float


@dataclass(frozen=True)
class TradeResult:
    intent: EntryIntent
    entry_price: Decimal
    exit_price: Decimal
    entry_ms: int
    entry_seq: int
    exit_ms: int
    exit_seq: int
    reason: str
    gross_pips: Decimal
    commission_pips: Decimal
    net_pips: Decimal
    initial_risk_overrun: bool
    emergency_seen: bool
    entry_invalidation: ExecutionMark | None = None
    emergency_trigger: ExecutionMark | None = None
    initial_tip_trigger: int | None = None
    final_tip_trigger: int | None = None
    tip_updates: tuple[TipUpdate, ...] = ()
    exit_observation: ExitObservation | None = None
    competing_market_exit: str | None = None


@dataclass(frozen=True)
class GapCensoredPosition:
    intent: EntryIntent
    entry_price: Decimal
    entry_seq: int
    entry_ms: int
    gap_from_ms: int
    gap_to_ms: int
    pending_exit_reason: str | None
    emergency_seen: bool
    initial_tip_trigger: int | None = None
    final_tip_trigger: int | None = None
    tip_updates: tuple[TipUpdate, ...] = ()
    exit_observation: ExitObservation | None = None
    emergency_trigger: ExecutionMark | None = None


class SyntheticExecution:

    def __init__(self, config):
        check(isinstance(config, ExecutionConfig),
              "Invalid execution configuration")

        self.config = config
        self.signals = FilteredSignalEngine(
            config.max_gap_ms
        )

        self.pending_entry = None
        self.position = None
        self.position_intent = None

        self.last_seq = None
        self.last_ms = None

        self.emergency_seen = False

        self.trades = []
        self.expired_entries = []
        self.ignored_entries = []
        self.censored_entries = []
        self.censored_positions = []

        self.entry_invalidations = {}
        self.emergency_events = {}

    @property
    def busy(self):
        return (
            self.pending_entry is not None
            or self.position is not None
        )

    def market_price(self, quote, direction):
        raw = Decimal(str(
            quote.ask if direction == 1
            else quote.bid
        ))

        price = (
            raw
            + direction
            * self.config.slippage_pipettes
            * PIPETTE
        )

        check(price > 0, "Invalid fill price")

        return price

    def select_intent(self, event):
        candidates = []

        if event.dd is not None:
            s = event.dd
            c = s.candidate

            candidates.append((
                c.armed_seq,
                c.strategy_id,
                c.direction,
                c.tip_anchor,
                c.trigger,
                s.ts,
                s.seq
            ))

        if (
            event.fb is not None
            and event.fb.accepted
        ):
            s = event.fb

            candidates.append((
                s.signal_bar_end_seq,
                s.strategy_id,
                s.direction,
                s.tip_anchor,
                s.trigger,
                s.ts,
                s.seq
            ))

        if not candidates:
            return None

        # Earliest armed candidate wins.
        # Stable strategy ID resolves exact ties.
        selected = min(
            candidates,
            key=lambda c: (c[0], c[1], c[2])
        )

        _, sid, d, tip, trigger, ts, seq = selected

        return EntryIntent(
            strategy_id=sid,
            observed_labels=tuple(sorted({
                c[1] for c in candidates
            })),
            direction=d,
            tip_anchor=tip,
            trigger=trigger,
            decision_ms=ts,
            decision_seq=seq
        )

    def process_entry(self, quote, seq):
        intent = self.pending_entry

        if intent is None:
            return

        ready = (
            intent.decision_ms
            + self.config.entry_latency_ms
        )

        deadline = (
            ready+self.config.entry_window_ms
        )

        if quote.ts > deadline:
            self.expired_entries.append(intent)
            self.pending_entry = None
            return

        if seq > intent.decision_seq:
            price = signal_pips(quote)
            invalidation = (
                intent.tip_anchor-intent.direction*AUTHOR["tip_break_pips"]
            )

            if (
                intent.direction
                * (price-invalidation) <= 0
            ):
                self.entry_invalidations.setdefault(
                    intent.decision_seq,
                    self.make_mark(quote, seq)
                )

        if (
            seq <= intent.decision_seq
            or quote.ts < ready
        ):
            return

        d = intent.direction

        fill = self.market_price(quote, d)

        self.position = StructuralExit(
            direction=d,
            fill_price=fill,
            fill_ms=quote.ts,
            fill_seq=seq,
            initial_anchor=intent.tip_anchor,
            anchor_known_seq=intent.decision_seq,
            overlay=self.config.overlay,
            target_trade_through_pipettes=(
                self.config.target_trade_through_pipettes
            )
        )

        self.position_intent = intent
        self.pending_entry = None
        self.emergency_seen = False

        # Protection becomes active at entry.
        # An adverse fill-event quote may immediately
        # create an exit request, but cannot fill it.
        m = self.position

        executable = Decimal(str(
            quote.bid if d == 1 else quote.ask
        ))

        price = signal_pips(quote)

        if d*(executable-m.emergency) <= 0:
            self.record_emergency(quote, seq)

            m.request_exit(
                "emergency_stop",
                quote, seq, price, executable
            )

        elif (
            m.tip_trigger is not None
            and d*(price-m.tip_trigger) <= 0
        ):
            m.request_exit(
                "technical_tip",
                quote, seq, price, executable
            )

    def known_pivot(self):
        if self.position is None:
            return None

        features = (
            self.signals.engine.context.features
        )

        kind = (
            "low"
            if self.position.direction == 1
            else "high"
        )

        # Only pivots published on the previous
        # event can be newly promoted here.
        for pivot in features.confirm_pivots():
            if (
                pivot.kind == kind
                and pivot.confirmed_seq == self.last_seq
            ):
                return pivot

        return None

    @staticmethod
    def make_mark(quote, seq):
        return ExecutionMark(
            ts=quote.ts,
            seq=seq,
            chart_price=signal_pips(quote),
            bid=quote.bid,
            ask=quote.ask
        )

    def record_emergency(self, quote, seq):
        self.emergency_seen = True

        self.emergency_events.setdefault(
            self.position_intent.decision_seq,
            self.make_mark(quote, seq)
        )

    def close_position(
        self, quote, seq, exit_price, reason,
        competing_market_exit=None
    ):
        m = self.position

        gross = (
            m.direction
            * (exit_price-m.fill_price)
            / PIP
        )

        commission = (
            2*self.config.commission_per_side_pips
        )

        result = TradeResult(
            intent=self.position_intent,
            entry_price=m.fill_price,
            exit_price=exit_price,
            entry_ms=m.fill_ms,
            entry_seq=m.fill_seq,
            exit_ms=quote.ts,
            exit_seq=seq,
            reason=reason,
            gross_pips=gross,
            commission_pips=commission,
            net_pips=gross-commission,
            initial_risk_overrun=(
                m.initial_risk_overrun
            ),
            emergency_seen=self.emergency_seen,
            entry_invalidation=(
                self.entry_invalidations.get(
                    self.position_intent.decision_seq
                )
            ),
            emergency_trigger=(
                self.emergency_events.get(
                    self.position_intent.decision_seq
                )
            ),
            initial_tip_trigger=m.initial_tip_trigger,
            final_tip_trigger=m.tip_trigger,
            tip_updates=tuple(m.tip_updates),
            exit_observation=m.exit_observation,
            competing_market_exit=competing_market_exit
        )

        self.trades.append(result)

        self.position = None
        self.position_intent = None
        self.emergency_seen = False

    def scheduled_exit(self, quote, seq):
        """Optional eligible clock-driven market exit; base has none."""
        return None

    def process_position(self, quote, seq):
        m = self.position

        if m is None:
            return

        d = m.direction

        executable = Decimal(str(
            quote.bid if d == 1 else quote.ask
        ))

        scheduled = self.scheduled_exit(quote, seq)

        if m.status == "open":
            pivot = self.known_pivot()

            observation = m.step(
                quote,
                seq,
                pivot=pivot,
                meaningful=(
                    True if pivot is not None else None
                )
            )

            if observation is None:
                if scheduled is not None:
                    self.close_position(
                        quote, seq, self.market_price(quote, -d),
                        scheduled[2]
                    )
                return

            if observation.reason == "target_observed":
                # Synthetic resting limit fill.
                # No favorable gap-price improvement.
                self.close_position(
                    quote, seq, m.target,
                    "target",
                    competing_market_exit=(
                        scheduled[2] if scheduled is not None else None
                    )
                )
                return

            if observation.reason == "emergency_stop":
                self.record_emergency(quote, seq)

            # A previously scheduled order can execute on this quote.
            # Newly observed technical/emergency orders cannot.
            if scheduled is not None:
                self.close_position(
                    quote, seq, self.market_price(quote, -d),
                    scheduled[2]
                )

            return

        observation = m.exit_observation

        # Explicit race policy: the resting target
        # remains active during a pending technical
        # market exit, unless emergency protection
        # has already triggered.
        if d*(executable-m.emergency) <= 0:
            self.record_emergency(quote, seq)

        eligible = [] if scheduled is None else [scheduled]

        if observation.reason != "emergency_stop":
            ready = (
                observation.ts
                + self.config.exit_latency_ms
            )

            if (
                seq > observation.seq
                and quote.ts >= ready
            ):
                eligible.append((
                    ready, 1, observation.reason
                ))

        emergency = self.emergency_events.get(
            self.position_intent.decision_seq
        )

        if emergency is not None:
            latency = self.config.emergency_latency_ms

            if latency is None:
                latency = self.config.exit_latency_ms

            ready = emergency.ts+latency

            if (
                seq > emergency.seq
                and quote.ts >= ready
            ):
                eligible.append((
                    ready, 0, "emergency_stop"
                ))

        # Preserve the frozen synthetic target-first policy, but
        # expose when a market exit could also execute on this event.
        if (
            not self.emergency_seen
            and d*(executable-m.target_threshold) >= 0
        ):
            competing = min(eligible)[2] if eligible else None
            self.close_position(
                quote, seq, m.target,
                "target_during_pending_exit",
                competing_market_exit=competing
            )
            return

        if eligible:
            _, _, reason = min(eligible)

            fill = self.market_price(
                quote, -d
            )

            self.close_position(
                quote, seq, fill, reason
            )

    def censor_gap(self, quote):
        """Preserve unresolved exposure without
        inventing a fill or realized P&L."""

        if self.pending_entry is not None:
            self.censored_entries.append((
                self.pending_entry,
                self.last_ms,
                quote.ts
            ))

            self.pending_entry = None

        if self.position is not None:
            m = self.position

            self.censored_positions.append(
                GapCensoredPosition(
                    intent=self.position_intent,
                    entry_price=m.fill_price,
                    entry_seq=m.fill_seq,
                    entry_ms=m.fill_ms,
                    gap_from_ms=self.last_ms,
                    gap_to_ms=quote.ts,
                    pending_exit_reason=(
                        m.exit_observation.reason
                        if m.exit_observation is not None
                        else None
                    ),
                    emergency_seen=self.emergency_seen,
                    initial_tip_trigger=m.initial_tip_trigger,
                    final_tip_trigger=m.tip_trigger,
                    tip_updates=tuple(m.tip_updates),
                    exit_observation=m.exit_observation,
                    emergency_trigger=self.emergency_events.get(
                        self.position_intent.decision_seq
                    )
                )
            )

            self.position = None
            self.position_intent = None
            self.emergency_seen = False

    def step(self, quote, seq, *, chart_event=True):
        check(type(chart_event) is bool, "Invalid chart event flag")
        check(isinstance(quote, Quote),
              "Invalid quote")

        check(
            type(seq) is int and seq >= 0
            and (
                self.last_seq is None
                or seq > self.last_seq
            ),
            "Noncausal sequence"
        )

        check(
            self.last_ms is None
            or quote.ts >= self.last_ms,
            "Timestamp regression"
        )

        was_busy = self.busy

        if self.signals.gap_before(quote):
            self.censor_gap(quote)

        # Existing positions and pending orders
        # are processed before new strategy signals.
        if self.position is not None:
            self.process_position(quote, seq)

        elif self.pending_entry is not None:
            self.process_entry(quote, seq)

        event = self.signals.step(quote, seq, chart_event=chart_event)

        intent = self.select_intent(event)

        if intent is not None:
            if was_busy or self.busy:
                self.ignored_entries.append(intent)

            else:
                self.pending_entry = intent

        self.last_seq = seq
        self.last_ms = quote.ts

        return event

    def summary(self):
        return {
            "closed_trades": len(self.trades),
            "net_pips": sum(
                (t.net_pips for t in self.trades),
                Decimal("0")
            ),
            "pending_entry": (
                self.pending_entry is not None
            ),
            "unresolved_position": (
                self.position is not None
            ),
            "pending_exit": (
                self.position is not None
                and self.position.status == "exit_pending"
            ),
            "expired_entries": len(
                self.expired_entries
            ),
            "ignored_entries": len(
                self.ignored_entries
            ),
            "censored_entries": len(
                self.censored_entries
            ),
            "censored_positions": len(
                self.censored_positions
            ),
            "data_gaps": len(
                self.signals.gap_log
            ),
            "entry_invalidations": len(
                self.entry_invalidations
            ),
            "emergency_observations": len(
                self.emergency_events
            ),
        }
