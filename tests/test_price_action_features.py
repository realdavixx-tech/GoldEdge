import unittest

from goldedge.price_action import EventBar

from goldedge.price_action_features import (
    PriceActionFeatures,
    measure_pullback,
)


def bar(i, price, high=None, low=None, count=70):
    return EventBar(
        i * 1000,
        i * 1000 + 500,
        i * 70,
        i * 70 + 69,
        price,
        price if high is None else high,
        price if low is None else low,
        price,
        count
    )


class FeatureTests(unittest.TestCase):

    def test_pivot_confirmation_delay(self):
        engine = PriceActionFeatures()

        prices = [11000, 11002, 11006, 11003, 11001]

        for i, p in enumerate(prices[:4]):
            self.assertEqual(engine.step(bar(i, p)), ())

        pivots = engine.step(bar(4, prices[4]))

        self.assertEqual(len(pivots), 1)
        self.assertEqual(pivots[0].kind, "high")
        self.assertEqual(pivots[0].price, 11006)
        self.assertEqual(pivots[0].occurrence_seq, 209)
        self.assertEqual(pivots[0].confirmed_seq, 349)

    def test_low_pivot(self):
        engine = PriceActionFeatures()

        for i, p in enumerate(
            [11006, 11004, 11000, 11003, 11005]
        ):
            pivots = engine.step(bar(i, p))

        self.assertEqual(len(pivots), 1)
        self.assertEqual(pivots[0].kind, "low")
        self.assertEqual(pivots[0].price, 11000)

    def test_equal_highs_not_strict_pivot(self):
        engine = PriceActionFeatures()

        for i, p in enumerate(
            [11000, 11002, 11006, 11006, 11001]
        ):
            pivots = engine.step(bar(i, p))

        self.assertEqual(pivots, ())

    def test_no_repainting(self):
        engine = PriceActionFeatures()

        for i, p in enumerate(
            [11000, 11002, 11006, 11003, 11001]
        ):
            pivots = engine.step(bar(i, p))

        original = pivots[0]

        engine.step(bar(5, 11010))

        self.assertEqual(original.price, 11006)
        self.assertEqual(original.confirmed_seq, 349)

    def test_uptrend_and_warmup(self):
        engine = PriceActionFeatures()

        for i in range(99):
            engine.step(bar(i, 11000 + i))

        self.assertIsNone(engine.trend())

        engine.step(bar(99, 11099))

        trend = engine.trend()

        self.assertEqual(trend.direction, 1)
        self.assertEqual(trend.displacement, 19)
        self.assertEqual(trend.efficiency, 1.0)
        self.assertTrue(trend.strong)

    def test_downtrend(self):
        engine = PriceActionFeatures()

        for i in range(100):
            engine.step(bar(i, 11000 - i))

        trend = engine.trend()

        self.assertEqual(trend.direction, -1)
        self.assertTrue(trend.strong)

    def test_sideways(self):
        engine = PriceActionFeatures()

        for i in range(100):
            engine.step(bar(i, 11000 + i % 2))

        trend = engine.trend()

        self.assertEqual(trend.direction, 0)
        self.assertFalse(trend.strong)

    def test_flat(self):
        engine = PriceActionFeatures()

        for i in range(100):
            engine.step(bar(i, 11000))

        self.assertEqual(engine.trend().direction, 0)
        self.assertEqual(engine.trend().efficiency, 0.0)

    def test_long_pullback(self):
        result = measure_pullback(
            1, 11000, 11020,
            [
                bar(0, 11016),
                bar(1, 11012, low=11010)
            ]
        )

        self.assertEqual(result.impulse_pips, 20)
        self.assertAlmostEqual(result.current_depth, 0.4)
        self.assertAlmostEqual(result.maximum_depth, 0.5)
        self.assertEqual(result.efficiency, 1.0)

    def test_short_pullback(self):
        result = measure_pullback(
            -1, 11020, 11000,
            [
                bar(0, 11004),
                bar(1, 11008, high=11010)
            ]
        )

        self.assertAlmostEqual(result.current_depth, 0.4)
        self.assertAlmostEqual(result.maximum_depth, 0.5)
        self.assertEqual(result.efficiency, 1.0)

    def test_partial_bar_rejected(self):
        engine = PriceActionFeatures()

        with self.assertRaises(ValueError):
            engine.step(bar(0, 11000, count=69))

        self.assertEqual(len(engine.bars), 0)

    def test_invalid_geometry(self):
        engine = PriceActionFeatures()

        with self.assertRaises(ValueError):
            engine.step(bar(0, 11000, high=10999))

    def test_duplicate_bar_rejected(self):
        engine = PriceActionFeatures()
        engine.step(bar(0, 11000))

        with self.assertRaises(ValueError):
            engine.step(bar(0, 11000))

        self.assertEqual(len(engine.bars), 1)

    def test_invalid_impulse(self):
        with self.assertRaises(ValueError):
            measure_pullback(
                1, 11020, 11000,
                [bar(0, 11001)]
            )


if __name__ == "__main__":
    unittest.main()
