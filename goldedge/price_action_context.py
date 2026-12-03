"""BOOK-010 automatic context prototype.

Synthetic-only causal impulse and pullback selection.
Fixed 20-bar impulse window is a systematic interpretation.
No historical loaders, orders or registry access.
"""
from collections import deque
from dataclasses import dataclass
from statistics import median

from .price_action_baseline import AUTHOR, CHART, FEATURES, FB, SYNTHETIC
from .execution import Quote, check
from .price_action import EventBarBuilder, signal_pips
from .price_action_features import (
    PriceActionFeatures,
    measure_pullback,
)
from .price_action_dd import DDContext
from .price_action_fb import FBContext


CONTEXT_MS = CHART["context_minutes"] * 60 * 1000


@dataclass(frozen=True)
class Impulse:
    impulse_id: str
    direction: int
    start: int
    end: int
    start_seq: int
    end_seq: int
    end_ms: int
    median_range: float
    range_ratio: float | None
    duration_ratio: float | None
    close_location_fraction: float
    straight: bool
    strong: bool
    forceful: bool


@dataclass(frozen=True)
class ContextSnapshot:
    impulse: Impulse
    as_of_seq: int
    as_of_ms: int
    pullback_bars: int
    current_depth: float
    maximum_depth: float
    adverse_fraction: float
    efficiency: float
    ema_near: bool
    core_pullback: bool

    def dd_context(self, path_clear=None, stop_fit=None):
        return DDContext(
            direction=self.impulse.direction,
            trend_pullback_ok=self.core_pullback,
            ema_ok=self.ema_near,
            path_clear=path_clear,
            stop_fit=stop_fit,
            strong_context=self.impulse.strong,
        )

    def fb_context(self, path_clear=None, stop_fit=None):
        return FBContext(
            as_of_seq=self.as_of_seq,
            forceful_impulse=self.impulse.forceful,
            straight_substantial_pullback=(
                self.core_pullback
            ),
            ema_zone=self.ema_near,
            ema_lag=(
                self.impulse.forceful
                and self.core_pullback
                and not self.ema_near
            ),
            path_clear=path_clear,
            stop_fit=stop_fit,
        )


class ContextTracker:

    def __init__(self):
        self.builder = EventBarBuilder()
        self.features = PriceActionFeatures()
        self.history = deque(maxlen=FEATURES["trend_window_bars"]+SYNTHETIC["pre_impulse_reference_bars"])

        self.available_impulse = None
        self.active_impulse = None

        self.pullback = []
        self.snapshot = None

        self.first_break_seq = None
        self.last_retire_reason = None

        self.minimum_start_seq = 0
        self.first_ms = None

    def discover_impulse(self):
        """Use completed data available before pullback."""

        trend = self.features.trend()

        if trend is None or trend.direction == 0:
            return None

        if len(self.history) < self.history.maxlen:
            return None

        bars = tuple(self.history)
        reference = bars[:SYNTHETIC["pre_impulse_reference_bars"]]
        impulse = bars[SYNTHETIC["pre_impulse_reference_bars"]:]

        first = impulse[0]
        last = impulse[-1]

        if last.end_ms - self.first_ms < CONTEXT_MS:
            return None

        if last.end_ms - first.start_ms > CONTEXT_MS:
            return None

        if first.start_seq < self.minimum_start_seq:
            return None

        d = trend.direction
        start = first.open

        end = (
            max(b.high for b in impulse)
            if d == 1
            else min(b.low for b in impulse)
        )

        if d * (end - start) < FEATURES["impulse_min_pips"]:
            return None

        # Require the directional extreme to belong
        # to the latest completed impulse bar.
        if end != (last.high if d == 1 else last.low):
            return None

        ranges = [b.high-b.low for b in impulse]

        base_range = median(
            b.high-b.low for b in reference
        )

        base_duration = median(
            b.end_ms-b.start_ms for b in reference
        )

        impulse_range = median(ranges)

        impulse_duration = median(
            b.end_ms-b.start_ms for b in impulse
        )

        range_ratio = (
            impulse_range / base_range
            if base_range > 0 else None
        )

        duration_ratio = (
            impulse_duration / base_duration
            if base_duration > 0 else None
        )

        locations = []

        for b in impulse:
            width = b.high-b.low

            if width == 0:
                locations.append(0.0)

            elif d == 1:
                locations.append(
                    (b.close-b.low)/width
                )

            else:
                locations.append(
                    (b.high-b.close)/width
                )

        location_fraction = (
            sum(x >= FB["spike_close_location_min"] for x in locations)
            / len(locations)
        )

        # A strict uninterrupted impulse cannot
        # breach the previous adverse extreme.
        straight = all(
            current.low >= previous.low
            if d == 1
            else current.high <= previous.high
            for previous, current
            in zip(impulse, impulse[1:])
        )

        forceful = (
            straight
            and trend.strong
            and range_ratio is not None
            and range_ratio >= FB["spike_range_ratio_min"]
            and duration_ratio is not None
            and duration_ratio <= FB["spike_duration_ratio_max"]
            and location_fraction >= FB["spike_close_location_fraction_min"]
        )

        return Impulse(
            impulse_id=f"BV010-I-{last.end_seq}-{d}",
            direction=d,
            start=start,
            end=end,
            start_seq=first.start_seq,
            end_seq=last.end_seq,
            end_ms=last.end_ms,
            median_range=impulse_range,
            range_ratio=range_ratio,
            duration_ratio=duration_ratio,
            close_location_fraction=location_fraction,
            straight=straight,
            strong=trend.strong,
            forceful=forceful,
        )

    def retire(self, reason, seq):
        self.last_retire_reason = reason

        self.available_impulse = None
        self.active_impulse = None

        self.pullback.clear()
        self.snapshot = None
        self.first_break_seq = None

        # Prevent immediate rediscovery of the
        # same historical impulse window.
        self.minimum_start_seq = seq + 1

    def step(self, quote, seq):
        """Process each quote once, before publishing
        any bar completed by that quote.
        """

        previous = (
            self.history[-1] if self.history else None
        )

        previous_partial = self.builder.partial

        closed = self.builder.step(quote, seq)
        price = signal_pips(quote)

        if self.first_ms is None:
            self.first_ms = quote.ts

        if self.active_impulse is not None:
            impulse = self.active_impulse
            d = impulse.direction

            if d * (price-impulse.start) < 0:
                self.retire("anchor_broken", seq)

            elif d * (price-impulse.end) > 0:
                self.retire("impulse_superseded", seq)

            elif quote.ts-impulse.end_ms > CONTEXT_MS:
                self.retire("context_expired", seq)

            elif self.pullback and self.first_break_seq is None:
                trigger = (
                    previous.high + AUTHOR["entry_break_pips"] if d == 1
                    else previous.low - AUTHOR["entry_break_pips"]
                )

                if d * (price-trigger) >= 0:
                    self.first_break_seq = seq

        elif self.available_impulse is not None:
            impulse = self.available_impulse
            d = impulse.direction

            adverse = (
                previous.low - AUTHOR["entry_break_pips"] if d == 1
                else previous.high + AUTHOR["entry_break_pips"]
            )

            # Do not freeze an outdated extreme if
            # this partial bar already extended it.
            extended = (
                previous_partial is not None
                and (
                    previous_partial.high > impulse.end
                    if d == 1
                    else previous_partial.low < impulse.end
                )
            )

            if (
                d * (price-adverse) <= 0
                and not extended
                and quote.ts-impulse.end_ms <= CONTEXT_MS
            ):
                if d * (price-impulse.start) < 0:
                    self.retire("anchor_broken", seq)

                else:
                    self.active_impulse = impulse
                    self.available_impulse = None

                    self.first_break_seq = None
                    self.pullback.clear()

        if closed is not None:
            self.history.append(closed)
            self.features.step(closed)

            if self.active_impulse is not None:
                self.pullback.append(closed)
                self.update_snapshot()

            else:
                self.available_impulse = (
                    self.discover_impulse()
                )

        return self.snapshot

    def update_snapshot(self):
        impulse = self.active_impulse

        result = measure_pullback(
            impulse.direction,
            impulse.start,
            impulse.end,
            self.pullback
        )

        bar = self.pullback[-1]
        ema = self.features.ema.value

        near = (
            ema is not None
            and bar.low-FEATURES["ema_tolerance_pips"] <= ema <= bar.high+FEATURES["ema_tolerance_pips"]
        )

        core = (
            FEATURES["pullback_depth_core"][0] <= result.maximum_depth <= FEATURES["pullback_depth_core"][1]
            and result.current_depth > 0
            and result.adverse_fraction >= FEATURES["pullback_adverse_fraction_min"]
            and result.efficiency >= FEATURES["pullback_efficiency_min"]
        )

        self.snapshot = ContextSnapshot(
            impulse=impulse,
            as_of_seq=bar.end_seq,
            as_of_ms=bar.end_ms,
            pullback_bars=len(self.pullback),
            current_depth=result.current_depth,
            maximum_depth=result.maximum_depth,
            adverse_fraction=result.adverse_fraction,
            efficiency=result.efficiency,
            ema_near=near,
            core_pullback=core,
        )
