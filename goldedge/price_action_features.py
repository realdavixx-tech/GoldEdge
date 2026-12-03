"""BOOK-010 causal price-action features.

Synthetic engineering only.
Numerical thresholds are systematic interpretations.
No market data, registry access or order execution.
"""
from collections import deque
from dataclasses import dataclass

from .price_action_baseline import AUTHOR, FEATURES
from .execution import check
from .price_action import EventBar, ClosedBarEMA


@dataclass(frozen=True)
class Pivot:
    kind: str
    price: int
    occurrence_ms: int
    occurrence_seq: int
    confirmed_ms: int
    confirmed_seq: int
    # Bar-end occurrence is a proxy; keep the earliest possible clock.
    occurrence_bar_start_seq: int | None = None


@dataclass(frozen=True)
class Trend:
    direction: int
    displacement: int
    ema_slope: float
    directional_fraction: float
    efficiency: float
    strong: bool


@dataclass(frozen=True)
class Pullback:
    impulse_pips: int
    current_depth: float
    maximum_depth: float
    adverse_fraction: float
    efficiency: float


def validate_bar(bar):
    check(isinstance(bar, EventBar), "Invalid bar")
    check(bar.count == AUTHOR["event_count"], "Expected completed 70-event bar")

    check(
        all(type(v) is int for v in (
            bar.start_ms, bar.end_ms,
            bar.start_seq, bar.end_seq,
            bar.open, bar.high, bar.low, bar.close
        )),
        "Invalid bar field"
    )

    check(
        0 <= bar.start_ms <= bar.end_ms,
        "Invalid bar timestamps"
    )

    check(
        0 <= bar.start_seq <= bar.end_seq
        and bar.end_seq - bar.start_seq + 1 >= bar.count,
        "Invalid bar sequence"
    )

    check(
        0 < bar.low <= min(bar.open, bar.close)
        and max(bar.open, bar.close) <= bar.high,
        "Invalid OHLC geometry"
    )


def validate_order(previous, current):
    check(
        current.start_seq > previous.end_seq,
        "Overlapping bars"
    )

    check(
        current.start_ms >= previous.end_ms,
        "Bar timestamp regression"
    )


class PriceActionFeatures:

    def __init__(self):
        self.ema = ClosedBarEMA()

        self.bars = deque(maxlen=FEATURES["trend_window_bars"])
        self.ema_history = deque(maxlen=FEATURES["ema_slope_lookback"]+1)
        self.pivot_window = deque(maxlen=2*FEATURES["pivot_left_right_bars"]+1)

    def step(self, bar):
        validate_bar(bar)

        if self.bars:
            validate_order(self.bars[-1], bar)

        self.bars.append(bar)
        self.pivot_window.append(bar)

        value = self.ema.update(bar)

        if value is not None:
            self.ema_history.append(value)

        return self.confirm_pivots()

    def confirm_pivots(self):
        radius = FEATURES["pivot_left_right_bars"]
        if len(self.pivot_window) != 2*radius+1:
            return ()

        bars = tuple(self.pivot_window)
        center = bars[radius]
        confirmation = bars[-1]

        left = bars[:radius]
        right = bars[radius+1:]
        neighbors = left + right

        result = []

        # Strict local extrema are a provisional SI.
        # Equal highs/lows belong to the separate
        # boundary-detection workstream.

        high = (
            all(center.high > b.high for b in neighbors)
            and center.high - min(b.low for b in left) >= FEATURES["pivot_prominence_synthetic_pips"]
            and center.high - min(b.low for b in right) >= FEATURES["pivot_prominence_synthetic_pips"]
        )

        low = (
            all(center.low < b.low for b in neighbors)
            and max(b.high for b in left) - center.low >= FEATURES["pivot_prominence_synthetic_pips"]
            and max(b.high for b in right) - center.low >= FEATURES["pivot_prominence_synthetic_pips"]
        )

        if high:
            result.append(Pivot(
                "high", center.high,
                center.end_ms, center.end_seq,
                confirmation.end_ms,
                confirmation.end_seq,
                center.start_seq
            ))

        if low:
            result.append(Pivot(
                "low", center.low,
                center.end_ms, center.end_seq,
                confirmation.end_ms,
                confirmation.end_seq,
                center.start_seq
            ))

        return tuple(result)

    def trend(self):
        if (
            not self.ema.ready
            or len(self.bars) < FEATURES["trend_window_bars"]
            or len(self.ema_history) < FEATURES["ema_slope_lookback"]+1
        ):
            return None

        closes = [b.close for b in self.bars]
        changes = [
            b - a for a, b in zip(closes, closes[1:])
        ]

        displacement = closes[-1] - closes[0]
        path = sum(abs(x) for x in changes)

        slope = (
            self.ema_history[-1] -
            self.ema_history[0]
        )

        sign = (
            1 if displacement > 0 else
            -1 if displacement < 0 else 0
        )

        fraction = (
            sum(sign * x > 0 for x in changes)
            / len(changes)
            if sign else 0.0
        )

        efficiency = (
            abs(displacement) / path if path else 0.0
        )

        direction = (
            sign if
            sign * slope >= FEATURES["ema_slope_min_pips"]
            and fraction >= FEATURES["trend_direction_fraction_min"]
            and efficiency >= FEATURES["trend_efficiency_min"]
            else 0
        )

        strong = (
            direction != 0
            and fraction >= FEATURES["strong_direction_fraction_min"]
            and efficiency >= FEATURES["strong_efficiency_min"]
        )

        return Trend(
            direction, displacement, slope,
            fraction, efficiency, strong
        )


def measure_pullback(
    direction, impulse_start, impulse_end, bars
):
    """Measure a pullback using already-known impulse anchors.

    Does not discover or retrospectively select the impulse.
    Depth uses adverse OHLC extremes and closed prices.
    """

    check(
        type(direction) is int and direction in (-1, 1),
        "Invalid direction"
    )

    check(
        type(impulse_start) is int
        and type(impulse_end) is int
        and impulse_start > 0
        and impulse_end > 0,
        "Invalid impulse prices"
    )

    impulse = direction * (impulse_end - impulse_start)

    check(impulse > 0, "Invalid impulse orientation")

    bars = tuple(bars)
    check(bool(bars), "Pullback bars required")

    previous = None

    for bar in bars:
        validate_bar(bar)
        if previous is not None:
            validate_order(previous, bar)
        previous = bar

    prices = [impulse_end] + [b.close for b in bars]

    changes = [
        b - a for a, b in zip(prices, prices[1:])
    ]

    path = sum(abs(x) for x in changes)

    adverse = direction * (
        impulse_end - prices[-1]
    )

    extreme = (
        min(b.low for b in bars)
        if direction == 1
        else max(b.high for b in bars)
    )

    maximum = max(
        0, direction * (impulse_end - extreme)
    )

    fraction = (
        sum(direction * x < 0 for x in changes)
        / len(changes)
    )

    efficiency = (
        max(0, adverse) / path if path else 0.0
    )

    return Pullback(
        impulse,
        adverse / impulse,
        maximum / impulse,
        fraction,
        efficiency
    )
