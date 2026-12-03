"""BOOK-010 Double Doji Break: synthetic detector.

BV010-S01 and BV010-S01.W.
Context and risk approval are external dependencies.
No historical loaders, order fills or registry access.
"""
from dataclasses import dataclass
from statistics import median
import math

from .price_action_baseline import AUTHOR, FEATURES, DD
from .execution import Quote, check
from .price_action import signal_pips
from .price_action_features import (
    validate_bar,
    validate_order,
)


@dataclass(frozen=True)
class DDContext:
    direction: int
    trend_pullback_ok: bool | None
    ema_ok: bool | None
    path_clear: bool | None
    stop_fit: bool | None
    strong_context: bool = False


@dataclass(frozen=True)
class DDCandidate:
    strategy_id: str
    direction: int
    signal: int
    trigger: int
    tip_anchor: int
    invalidation: int
    armed_ms: int
    armed_seq: int
    group_size: int
    dispersion: int
    compression: float


@dataclass(frozen=True)
class DDSignal:
    candidate: DDCandidate
    ts: int
    seq: int
    signal_price: int
    bid: float
    ask: float


def detect_dd(group, impulse_median_range, context):
    """Evaluate an explicitly selected group of adjacent
    completed bars using information known at arming.
    """

    check(isinstance(context, DDContext),
          "Invalid DD context")

    direction = context.direction

    check(type(direction) is int
          and direction in (-1, 1),
          "Invalid direction")

    group = tuple(group)

    if not DD["group_min"] <= len(group) <= DD["group_max"]:
        return None

    previous = None

    for bar in group:
        validate_bar(bar)

        if previous is not None:
            validate_order(previous, bar)

        previous = bar

    gates = (
        context.trend_pullback_ok,
        context.ema_ok,
        context.path_clear,
        context.stop_fit,
    )

    if not all(gate is True for gate in gates):
        return None

    if (
        not isinstance(impulse_median_range, (int, float))
        or not math.isfinite(impulse_median_range)
        or impulse_median_range <= 0
    ):
        return None

    ranges = []

    for bar in group:
        size = bar.high - bar.low
        body = abs(bar.close - bar.open)

        body_fraction = body / size if size else 0.0

        if size > DD["small_range_pips"] and body_fraction > DD["body_fraction_max"]:
            return None

        ranges.append(size)

    compression = (
        median(ranges) / impulse_median_range
    )

    if compression > DD["compression_ratio_max"]:
        return None

    extremes = [
        b.high if direction == 1 else b.low
        for b in group
    ]

    dispersion = max(extremes) - min(extremes)

    strategy_id = "BV010-S01"

    if dispersion > DD["dispersion_core_pips"]:
        if dispersion > DD["dispersion_strong_variant_pips"] or context.strong_context is not True:
            return None

        strategy_id = "BV010-S01.W"

    signal = (
        max(extremes) if direction == 1
        else min(extremes)
    )

    tip = (
        min(b.low for b in group)
        if direction == 1
        else max(b.high for b in group)
    )

    last = group[-1]

    return DDCandidate(
        strategy_id=strategy_id,
        direction=direction,
        signal=signal,
        trigger=signal + direction*AUTHOR["entry_break_pips"],
        tip_anchor=tip,
        invalidation=tip - direction*AUTHOR["tip_break_pips"],
        armed_ms=last.end_ms,
        armed_seq=last.end_seq,
        group_size=len(group),
        dispersion=dispersion,
        compression=compression,
    )


class ArmedDD:
    """One-shot intrabar trigger for a frozen candidate.

    The caller must retire or replace a candidate if a
    newly completed setup changes its geometry.
    """

    def __init__(self, candidate, expiry_bars=FEATURES["candidate_expiry_bars"]):
        check(isinstance(candidate, DDCandidate),
              "Invalid candidate")

        check(type(expiry_bars) is int
              and expiry_bars > 0,
              "Invalid expiry")

        self.candidate = candidate
        self.expiry_bars = expiry_bars
        self.completed_bars = 0

        self.status = "armed"
        self.last_seq = candidate.armed_seq
        self.last_ms = candidate.armed_ms

    def step(
        self,
        quote,
        seq,
        *,
        context_valid,
        bar_closed=False
    ):
        check(isinstance(quote, Quote),
              "Invalid quote")

        check(type(seq) is int
              and seq > self.last_seq,
              "Noncausal event sequence")

        check(quote.ts >= self.last_ms,
              "Timestamp regression")

        check(type(bar_closed) is bool,
              "Invalid bar close flag")

        self.last_seq = seq
        self.last_ms = quote.ts

        if self.status != "armed":
            return None

        if context_valid is not True:
            self.status = "context_invalid"
            return None

        c = self.candidate
        price = signal_pips(quote)

        if c.direction * (price - c.invalidation) <= 0:
            self.status = "invalidated"
            return None

        if c.direction * (price - c.trigger) >= 0:
            self.status = "triggered"

            return DDSignal(
                c, quote.ts, seq,
                price, quote.bid, quote.ask
            )

        if bar_closed:
            self.completed_bars += 1

            if self.completed_bars >= self.expiry_bars:
                self.status = "expired"

        return None
