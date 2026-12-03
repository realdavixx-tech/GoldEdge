"""BOOK-010 synthetic event-bar infrastructure.

No historical loaders, registry access, or trading execution.
Rounded signal prices are separate from executable quotes.
"""
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

from .price_action_baseline import AUTHOR, CHART
from .execution import Quote, check


PIP = Decimal(str(CHART["pip"]))


def signal_pips(quote: Quote) -> int:
    midpoint = (
        Decimal(str(quote.bid)) +
        Decimal(str(quote.ask))
    ) / 2

    return int(
        (midpoint / PIP).to_integral_value(
            rounding=ROUND_HALF_UP
        )
    )


@dataclass(frozen=True)
class EventBar:
    start_ms: int
    end_ms: int
    start_seq: int
    end_seq: int
    open: int
    high: int
    low: int
    close: int
    count: int


class EventBarBuilder:
    def __init__(self, event_count=AUTHOR["event_count"]):
        check(
            type(event_count) is int and event_count > 0,
            "Invalid event count"
        )
        self.event_count = event_count
        self.last_ts = None
        self.last_seq = None
        self._partial = None

    @property
    def partial(self):
        return self._partial

    def step(self, quote: Quote, seq: int):
        check(isinstance(quote, Quote), "Invalid quote")
        check(type(seq) is int and seq >= 0,
              "Invalid sequence")

        check(
            self.last_ts is None or quote.ts >= self.last_ts,
            "Timestamp regression"
        )
        check(
            self.last_seq is None or seq > self.last_seq,
            "Sequence regression"
        )

        price = signal_pips(quote)
        self.last_ts = quote.ts
        self.last_seq = seq
        previous = self._partial

        if previous is None:
            bar = EventBar(
                quote.ts, quote.ts, seq, seq,
                price, price, price, price, 1
            )
        else:
            bar = EventBar(
                previous.start_ms,
                quote.ts,
                previous.start_seq,
                seq,
                previous.open,
                max(previous.high, price),
                min(previous.low, price),
                price,
                previous.count + 1
            )

        if bar.count == self.event_count:
            self._partial = None
            return bar

        self._partial = bar
        return None


class ClosedBarEMA:
    def __init__(self, period=AUTHOR["ema_period"], warmup=CHART["warmup_bars"]):
        check(type(period) is int and period > 0,
              "Invalid EMA period")
        check(type(warmup) is int and warmup >= period,
              "Invalid warmup")

        self.period = period
        self.warmup = warmup
        self.alpha = 2.0 / (period + 1)
        self.count = 0
        self.value = None
        self._seed = []
        self._last_seq = None

    @property
    def ready(self):
        return self.count >= self.warmup

    def update(self, bar: EventBar):
        check(isinstance(bar, EventBar), "Invalid bar")
        check(
            self._last_seq is None
            or bar.start_seq > self._last_seq,
            "Overlapping or repeated bar"
        )

        self._last_seq = bar.end_seq
        self.count += 1

        if self.value is None:
            self._seed.append(bar.close)

            if len(self._seed) == self.period:
                self.value = sum(self._seed) / self.period
                self._seed.clear()
        else:
            self.value += self.alpha * (
                bar.close - self.value
            )

        return self.value
