import unittest
from dataclasses import replace

from goldedge.execution import Quote
from goldedge.price_action import EventBar

from goldedge.price_action_dd import (
    DDContext,
    detect_dd,
    ArmedDD,
)


def bar(i, o, h, l, c):
    return EventBar(
        i * 1000, i * 1000 + 500,
        i * 70, i * 70 + 69,
        o, h, l, c, 70
    )


def group():
    return [
        bar(0, 11010, 11012, 11009, 11010),
        bar(1, 11011, 11013, 11010, 11011),
    ]


def context(direction=1):
    return DDContext(
        direction, True, True, True, True
    )


def candidate():
    return detect_dd(group(), 5, context())


def quote(pips, ts=2000):
    p = pips / 10000
    return Quote(ts, p, p)


class DDTests(unittest.TestCase):

    def test_long_geometry(self):
        c = candidate()

        self.assertIsNotNone(c)
        self.assertEqual(c.strategy_id, "BV010-S01")
        self.assertEqual(c.signal, 11013)
        self.assertEqual(c.trigger, 11014)
        self.assertEqual(c.tip_anchor, 11009)
        self.assertEqual(c.invalidation, 11008)
        self.assertAlmostEqual(c.compression, 0.6)

    def test_short_mirror(self):
        mirrored = []

        for b in group():
            mirrored.append(replace(
                b,
                open=22000-b.open,
                high=22000-b.low,
                low=22000-b.high,
                close=22000-b.close
            ))

        c = detect_dd(mirrored, 5, context(-1))

        self.assertEqual(c.trigger, 10986)
        self.assertEqual(c.invalidation, 10992)

    def test_single_bar_rejected(self):
        self.assertIsNone(
            detect_dd(group()[:1], 5, context())
        )

    def test_noncompressed_group_rejected(self):
        self.assertIsNone(
            detect_dd(group(), 3, context())
        )

    def test_large_doji_allowed_if_compressed(self):
        bars = [
            bar(0, 11010, 11012, 11008, 11010),
            bar(1, 11010, 11012, 11008, 11010),
        ]

        self.assertIsNotNone(
            detect_dd(bars, 5, context())
        )

    def test_large_body_rejected(self):
        bars = group()

        bars[0] = bar(
            0, 11008, 11013, 11008, 11013
        )

        self.assertIsNone(
            detect_dd(bars, 10, context())
        )

    def test_unknown_gates_rejected(self):
        for name in (
            "trend_pullback_ok", "ema_ok",
            "path_clear", "stop_fit"
        ):
            for value in (None, False):
                with self.subTest(gate=name, value=value):
                    ctx = replace(
                        context(), **{name: value}
                    )

                    self.assertIsNone(
                        detect_dd(group(), 5, ctx)
                    )

    def test_wider_dispersion_variant(self):
        bars = group()
        bars[1] = bar(
            1, 11012, 11014, 11011, 11012
        )

        self.assertIsNone(
            detect_dd(bars, 5, context())
        )

        ctx = replace(
            context(), strong_context=True
        )

        c = detect_dd(bars, 5, ctx)

        self.assertEqual(c.strategy_id, "BV010-S01.W")
        self.assertEqual(c.dispersion, 2)

    def test_intrabar_trigger_once(self):
        a = ArmedDD(candidate())

        self.assertIsNone(
            a.step(quote(11013), 140,
                   context_valid=True)
        )

        s = a.step(
            quote(11014), 141,
            context_valid=True
        )

        self.assertIsNotNone(s)
        self.assertEqual(s.signal_price, 11014)
        self.assertEqual(a.status, "triggered")

        self.assertIsNone(
            a.step(quote(11015), 142,
                   context_valid=True)
        )

    def test_arming_event_cannot_trigger(self):
        c = candidate()
        a = ArmedDD(c)

        with self.assertRaises(ValueError):
            a.step(
                quote(11014, c.armed_ms),
                c.armed_seq,
                context_valid=True
            )

        self.assertEqual(a.status, "armed")

    def test_later_sequence_same_timestamp(self):
        c = candidate()
        a = ArmedDD(c)

        s = a.step(
            quote(11014, c.armed_ms),
            c.armed_seq + 1,
            context_valid=True
        )

        self.assertIsNotNone(s)

    def test_adverse_break_cancels(self):
        a = ArmedDD(candidate())

        self.assertIsNone(
            a.step(quote(11008), 140,
                   context_valid=True)
        )

        self.assertEqual(a.status, "invalidated")

        self.assertIsNone(
            a.step(quote(11014), 141,
                   context_valid=True)
        )

    def test_expiry(self):
        a = ArmedDD(candidate())

        for i in range(12):
            self.assertIsNone(
                a.step(
                    quote(11012, 2000+i),
                    140+i,
                    context_valid=True,
                    bar_closed=True
                )
            )

        self.assertEqual(a.status, "expired")

        self.assertIsNone(
            a.step(quote(11014, 2020), 160,
                   context_valid=True)
        )

    def test_context_loss_cancels(self):
        a = ArmedDD(candidate())

        self.assertIsNone(
            a.step(quote(11014), 140,
                   context_valid=None)
        )

        self.assertEqual(a.status, "context_invalid")

    def test_raw_execution_prices_preserved(self):
        a = ArmedDD(candidate())
        q = Quote(2000, 1.10136, 1.10144)

        s = a.step(q, 140, context_valid=True)

        self.assertIsNotNone(s)
        self.assertEqual(s.bid, q.bid)
        self.assertEqual(s.ask, q.ask)
        self.assertEqual(s.signal_price, 11014)


if __name__ == "__main__":
    unittest.main()
