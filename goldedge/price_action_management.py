"""BOOK-010 synthetic structural exit management.

X00: fixed bracket control.
X01: initial technical stop control.
X02: causal structural tightening.

Produces exit observations, not broker fills.
No historical loaders, orders or registry access.
"""
from dataclasses import dataclass
from decimal import Decimal

from .price_action_baseline import AUTHOR, CHART, MANAGEMENT, EXEC
from .execution import Quote, check
from .price_action import signal_pips, PIP
from .price_action_features import Pivot


PIPETTE = Decimal(str(CHART["pipette"]))

OVERLAYS = (
    "BV010-X00",
    "BV010-X01",
    "BV010-X02",
)


@dataclass(frozen=True)
class ExitObservation:
    reason: str
    ts: int
    seq: int
    chart_price: int
    executable_price: Decimal
    bid: float
    ask: float


@dataclass(frozen=True)
class TipUpdate:
    old_anchor: int
    proposed_anchor: int
    old_trigger: int
    proposed_trigger: int
    activation_seq: int
    accepted: bool
    reason: str


class StructuralExit:

    def __init__(
        self,
        direction,
        fill_price,
        fill_ms,
        fill_seq,
        initial_anchor=None,
        anchor_known_seq=None,
        overlay=MANAGEMENT["main"],
        target_trade_through_pipettes=EXEC["synthetic_trade_through_pipettes"]
    ):
        check(
            type(direction) is int
            and direction in (-1, 1),
            "Invalid direction"
        )

        check(overlay in OVERLAYS,
              "Invalid management overlay")

        check(
            type(fill_ms) is int and fill_ms >= 0
            and type(fill_seq) is int and fill_seq >= 0,
            "Invalid fill clock"
        )

        check(
            type(target_trade_through_pipettes) is int
            and target_trade_through_pipettes >= 0,
            "Invalid target threshold"
        )

        fill = Decimal(str(fill_price))

        check(fill.is_finite() and fill > 0,
              "Invalid fill price")

        if overlay != "BV010-X00":
            check(
                type(initial_anchor) is int
                and initial_anchor > 1,
                "Invalid initial anchor"
            )

            check(
                type(anchor_known_seq) is int
                and 0 <= anchor_known_seq < fill_seq,
                "Anchor must precede fill"
            )

        self.direction = direction
        self.overlay = overlay

        self.fill_price = fill
        self.fill_ms = fill_ms
        self.fill_seq = fill_seq

        self.target = fill + direction*AUTHOR["target_from_fill_pips"]*PIP
        self.emergency = fill - direction*AUTHOR["emergency_from_fill_pips"]*PIP

        check(
            self.target > 0 and self.emergency > 0,
            "Invalid bracket"
        )

        self.target_threshold = (
            self.target
            + direction
            * target_trade_through_pipettes
            * PIPETTE
        )

        self.tip_anchor = (
            initial_anchor
            if overlay != "BV010-X00"
            else None
        )

        self.initial_tip_trigger = self.tip_trigger

        self.initial_risk_pips = (
            direction * (
                fill
                - Decimal(self.tip_trigger)*PIP
            ) / PIP
            if self.tip_trigger is not None
            else None
        )

        self.initial_risk_overrun = (
            self.initial_risk_pips is not None
            and self.initial_risk_pips > AUTHOR["emergency_from_fill_pips"]
        )

        self.initial_tip_beyond_fill = (
            self.initial_risk_pips is not None
            and self.initial_risk_pips <= 0
        )

        self.last_seq = fill_seq
        self.last_ms = fill_ms

        self.status = "open"
        self.exit_observation = None
        self.tip_updates = []

    @property
    def tip_trigger(self):
        if self.tip_anchor is None:
            return None

        return self.tip_anchor-self.direction*AUTHOR["tip_break_pips"]

    def request_exit(
        self, reason, quote, seq, price, executable
    ):
        result = ExitObservation(
            reason=reason,
            ts=quote.ts,
            seq=seq,
            chart_price=price,
            executable_price=executable,
            bid=quote.bid,
            ask=quote.ask
        )

        self.exit_observation = result
        self.status = "exit_pending"

        return result

    def step(
        self,
        quote,
        seq,
        *,
        pivot=None,
        meaningful=None
    ):
        check(isinstance(quote, Quote),
              "Invalid quote")

        check(
            type(seq) is int and seq > self.last_seq,
            "Noncausal event sequence"
        )

        check(quote.ts >= self.last_ms,
              "Timestamp regression")

        if pivot is not None:
            check(isinstance(pivot, Pivot),
                  "Invalid pivot")

            check(
                pivot.occurrence_seq
                <= pivot.confirmed_seq
                <= self.last_seq,
                "Pivot not previously confirmed"
            )

            check(
                pivot.occurrence_ms
                <= pivot.confirmed_ms
                <= self.last_ms,
                "Noncausal pivot timestamp"
            )

            check(
                type(pivot.price) is int
                and pivot.price > 1,
                "Invalid pivot price"
            )
            check(
                pivot.occurrence_bar_start_seq is None
                or (
                    type(pivot.occurrence_bar_start_seq) is int
                    and 0 <= pivot.occurrence_bar_start_seq <= pivot.occurrence_seq
                ),
                "Invalid pivot occurrence interval"
            )

        self.last_seq = seq
        self.last_ms = quote.ts

        if self.status != "open":
            return None

        d = self.direction

        executable = Decimal(str(
            quote.bid if d == 1 else quote.ask
        ))

        price = signal_pips(quote)

        # Existing venue protection is evaluated
        # before manual technical exit observations.

        if d*(executable-self.emergency) <= 0:
            return self.request_exit(
                "emergency_stop",
                quote, seq, price, executable
            )

        if d*(executable-self.target_threshold) >= 0:
            return self.request_exit(
                "target_observed",
                quote, seq, price, executable
            )

        trigger = self.tip_trigger

        if (
            trigger is not None
            and d*(price-trigger) <= 0
        ):
            return self.request_exit(
                "technical_tip",
                quote, seq, price, executable
            )

        # Promotion comes AFTER evaluation of the
        # existing stop. Never activate retroactively.

        if (
            pivot is not None
            and self.overlay == "BV010-X02"
        ):
            self.consider_promotion(
                pivot, meaningful, price, seq
            )

        return None

    def consider_promotion(
        self, pivot, meaningful, price, seq
    ):
        old = self.tip_anchor
        new = pivot.price
        d = self.direction

        expected_kind = (
            "low" if d == 1 else "high"
        )

        if meaningful is not True:
            reason = "structure_unqualified"

        elif pivot.kind != expected_kind:
            reason = "wrong_pivot_side"

        elif (
            pivot.occurrence_seq <= self.fill_seq
            or pivot.occurrence_ms < self.fill_ms
        ):
            reason = "pre_entry_pivot"

        elif (
            pivot.occurrence_bar_start_seq is not None
            and pivot.occurrence_bar_start_seq <= self.fill_seq
        ):
            reason = "entry_straddling_pivot"

        elif d*(new-old) <= 0:
            reason = "not_tighter"

        elif d*(price-new) <= 0:
            reason = "anchor_not_protected"

        else:
            reason = "confirmed_structure"

        accepted = reason == "confirmed_structure"

        self.tip_updates.append(TipUpdate(
            old_anchor=old,
            proposed_anchor=new,
            old_trigger=old-d*AUTHOR["tip_break_pips"],
            proposed_trigger=new-d*AUTHOR["tip_break_pips"],
            activation_seq=seq,
            accepted=accepted,
            reason=reason
        ))

        if accepted:
            self.tip_anchor = new

        return accepted
