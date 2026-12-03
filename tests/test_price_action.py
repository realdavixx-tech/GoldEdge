import unittest

from goldedge.execution import Quote
from goldedge.price_action import (
    signal_pips,
    EventBar,
    EventBarBuilder,
    ClosedBarEMA,
)


class EventBarTests(unittest.TestCase):

    def test_rounding_half_up(self):
        self.assertEqual(
            signal_pips(Quote(0, 1.10004, 1.10006)),
            11001
        )
        self.assertEqual(
            signal_pips(Quote(0, 1.10003, 1.10005)),
            11000
        )

    def test_raw_quote_unchanged(self):
        q = Quote(0, 1.10004, 1.10006)
        signal_pips(q)
        self.assertEqual(q.bid, 1.10004)
        self.assertEqual(q.ask, 1.10006)

    def test_exact_70_events(self):
        builder = EventBarBuilder()

        for i in range(69):
            self.assertIsNone(
                builder.step(Quote(i, 1.1, 1.1), i)
            )

        self.assertEqual(builder.partial.count, 69)

        bar = builder.step(Quote(69, 1.1, 1.1), 69)
        self.assertEqual(bar.count, 70)
        self.assertEqual(bar.start_seq, 0)
        self.assertEqual(bar.end_seq, 69)
        self.assertIsNone(builder.partial)

    def test_ohlc(self):
        builder = EventBarBuilder(4)
        prices = [1.1000, 1.1005, 1.0998, 1.1002]

        for i, p in enumerate(prices):
            bar = builder.step(Quote(i, p, p), i)

        self.assertEqual(
            (bar.open, bar.high, bar.low, bar.close),
            (11000, 11005, 10998, 11002)
        )

    def test_equal_timestamp(self):
        builder = EventBarBuilder(2)

        builder.step(Quote(100, 1.1, 1.1), 0)
        bar = builder.step(Quote(100, 1.1001, 1.1001), 1)

        self.assertEqual(bar.count, 2)
        self.assertEqual(bar.start_ms, bar.end_ms)

    def test_invalid_sequence(self):
        builder = EventBarBuilder()
        builder.step(Quote(100, 1.1, 1.1), 0)

        with self.assertRaises(ValueError):
            builder.step(Quote(101, 1.1, 1.1), 0)

    def test_timestamp_regression(self):
        builder = EventBarBuilder()
        builder.step(Quote(100, 1.1, 1.1), 0)

        with self.assertRaises(ValueError):
            builder.step(Quote(99, 1.1, 1.1), 1)

    def test_partial_snapshot_immutable(self):
        builder = EventBarBuilder(3)
        builder.step(Quote(0, 1.1, 1.1), 0)

        snapshot = builder.partial
        builder.step(Quote(1, 1.1001, 1.1001), 1)

        self.assertEqual(snapshot.count, 1)
        self.assertEqual(builder.partial.count, 2)

    def test_ema_warmup_and_seed(self):
        ema = ClosedBarEMA()

        for i in range(100):
            p = 11000 + i
            bar = EventBar(
                i, i, i, i, p, p, p, p, 70
            )
            ema.update(bar)

            if i == 19:
                self.assertEqual(ema.value, 11009.5)

            if i < 99:
                self.assertFalse(ema.ready)

        self.assertTrue(ema.ready)

    def test_ema_repeated_bar_rejected(self):
        ema = ClosedBarEMA()
        bar = EventBar(
            0, 0, 0, 69,
            11000, 11000, 11000, 11000, 70
        )

        ema.update(bar)

        with self.assertRaises(ValueError):
            ema.update(bar)


if __name__ == "__main__":
    unittest.main()
