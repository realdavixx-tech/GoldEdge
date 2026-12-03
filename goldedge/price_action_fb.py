"""BOOK-010 First Break: synthetic strategy component.

BV010-S02 and BV010-S02.E.
Consumes the first observed breach, including rejected
attempts. No historical loaders, orders or registry.
"""
from dataclasses import dataclass

from .price_action_baseline import AUTHOR, FB
from .execution import Quote, check
from .price_action import EventBarBuilder, signal_pips
from .price_action_features import validate_bar


@dataclass(frozen=True)
class FBContext:
    as_of_seq: int
    forceful_impulse: bool | None
    straight_substantial_pullback: bool | None
    ema_zone: bool | None
    ema_lag: bool | None
    path_clear: bool | None
    stop_fit: bool | None


@dataclass(frozen=True)
class FBDecision:
    impulse_id: str
    direction: int
    strategy_id: str | None
    reasons: tuple[str, ...]
    signal_bar_end_seq: int
    trigger: int
    tip_anchor: int
    invalidation: int
    ts: int
    seq: int
    signal_price: int
    bid: float
    ask: float

    @property
    def accepted(self):
        return self.strategy_id is not None


class FirstBreak:
    """Track one pullback after a known impulse.

    Start with its first completed pullback bar.
    Process every subsequent quote in sequence.
    Context must be known before the crossing event.
    """

    def __init__(
        self, direction, impulse_id,
        previous_bar, pullback_ordinal=1
    ):
        check(type(direction) is int
              and direction in (-1, 1),
              "Invalid direction")

        check(isinstance(impulse_id, str)
              and bool(impulse_id.strip()),
              "Invalid impulse ID")

        check(type(pullback_ordinal) is int
              and pullback_ordinal >= 1,
              "Invalid pullback ordinal")

        validate_bar(previous_bar)

        self.direction = direction
        self.impulse_id = impulse_id
        self.pullback_ordinal = pullback_ordinal
        self.previous_bar = previous_bar

        self.builder = EventBarBuilder()

        self.last_seq = previous_bar.end_seq
        self.last_ms = previous_bar.end_ms

        self.status = "tracking"
        self.decision = None

    @property
    def trigger(self):
        b = self.previous_bar

        return (
            b.high + AUTHOR["entry_break_pips"] if self.direction == 1
            else b.low - AUTHOR["entry_break_pips"]
        )

    def retire(self):
        if self.status == "tracking":
            self.status = "retired"

    def step(self, quote, seq, context=None):
        check(isinstance(quote, Quote),
              "Invalid quote")

        check(type(seq) is int
              and seq > self.last_seq,
              "Noncausal sequence")

        check(quote.ts >= self.last_ms,
              "Timestamp regression")

        if context is not None:
            check(isinstance(context, FBContext),
                  "Invalid context")

            check(type(context.as_of_seq) is int
                  and 0 <= context.as_of_seq <= self.last_seq,
                  "Noncausal context")

        self.last_seq = seq
        self.last_ms = quote.ts

        if self.status != "tracking":
            return None

        price = signal_pips(quote)
        trigger = self.trigger

        # Evaluate against the PREVIOUS completed bar.
        # The current event cannot replace that bar
        # before its crossing has been evaluated.

        if self.direction * (price - trigger) >= 0:
            return self.consume(
                quote, seq, price, context
            )

        closed = self.builder.step(quote, seq)

        if closed is not None:
            self.previous_bar = closed

        return None

    def consume(self, quote, seq, price, context):
        b = self.previous_bar
        reasons = []
        strategy_id = "BV010-S02"

        if self.pullback_ordinal != 1:
            reasons.append("not_first_pullback")

        if b.high - b.low > FB["signal_max_pips"]:
            reasons.append("signal_bar_too_large")

        if context is None:
            reasons.append("context_unknown")

        elif context.as_of_seq < b.end_seq:
            reasons.append("context_stale")

        else:
            gates = (
                ("forceful_impulse",
                 context.forceful_impulse),
                ("substantial_pullback",
                 context.straight_substantial_pullback),
                ("path_clear", context.path_clear),
                ("stop_fit", context.stop_fit),
            )

            for name, value in gates:
                if value is not True:
                    reasons.append(name)

            if context.ema_zone is True:
                pass

            elif (
                context.ema_zone is False
                and context.ema_lag is True
            ):
                strategy_id = "BV010-S02.E"

            else:
                reasons.append("ema_context")

        tip = (
            b.low if self.direction == 1
            else b.high
        )

        decision = FBDecision(
            impulse_id=self.impulse_id,
            direction=self.direction,
            strategy_id=(
                None if reasons else strategy_id
            ),
            reasons=tuple(reasons),
            signal_bar_end_seq=b.end_seq,
            trigger=self.trigger,
            tip_anchor=tip,
            invalidation=tip-self.direction*AUTHOR["tip_break_pips"],
            ts=quote.ts,
            seq=seq,
            signal_price=price,
            bid=quote.bid,
            ask=quote.ask,
        )

        self.decision = decision
        self.status = (
            "accepted" if decision.accepted
            else "rejected"
        )

        return decision
