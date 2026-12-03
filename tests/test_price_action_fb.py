import unittest
from dataclasses import replace

from goldedge.execution import Quote
from goldedge.price_action import EventBar

from goldedge.price_action_fb import (
    FBContext,
    FirstBreak,
)


def bar():
    return EventBar(
        0, 500, 0, 69,
        11010, 11012, 11008, 11009, 70
    )


def context(seq=69):
    return FBContext(
        seq, True, True,
        True, False, True, True
    )


def quote(pips, ts=1000):
    p = pips / 10000
    return Quote(ts, p, p)


def engine():
    return FirstBreak(1, "impulse-001", bar())


class FBTests(unittest.TestCase):

    def test_long_first_break(self):
        a = engine()
        d = a.step(quote(11013), 70, context())

        self.assertTrue(d.accepted)
        self.assertEqual(d.strategy_id, "BV010-S02")
        self.assertEqual(d.trigger, 11013)
        self.assertEqual(d.tip_anchor, 11008)
        self.assertEqual(d.invalidation, 11007)

    def test_short_mirror(self):
        b = bar()

        mirrored = replace(
            b,
            open=22000-b.open,
            high=22000-b.low,
            low=22000-b.high,
            close=22000-b.close
        )

        a = FirstBreak(-1, "short-001", mirrored)

        d = a.step(quote(10987), 70, context())

        self.assertTrue(d.accepted)
        self.assertEqual(d.trigger, 10987)
        self.assertEqual(d.invalidation, 10993)

    def test_touch_is_not_break(self):
        a = engine()

        self.assertIsNone(
            a.step(quote(11012), 70, context())
        )

        self.assertEqual(a.status, "tracking")

    def test_rejected_first_attempt_consumed(self):
        a = engine()

        ctx = replace(
            context(),
            straight_substantial_pullback=False
        )

        d = a.step(quote(11013), 70, ctx)

        self.assertFalse(d.accepted)
        self.assertIn("substantial_pullback", d.reasons)

        self.assertIsNone(
            a.step(quote(11014), 71, context())
        )

        self.assertEqual(a.status, "rejected")

    def test_unknown_context_consumes_attempt(self):
        a = engine()
        d = a.step(quote(11013), 70)

        self.assertFalse(d.accepted)
        self.assertIn("context_unknown", d.reasons)

    def test_later_pullback_rejected(self):
        a = FirstBreak(
            1, "impulse-001", bar(),
            pullback_ordinal=2
        )

        d = a.step(quote(11013), 70, context())

        self.assertFalse(d.accepted)
        self.assertIn("not_first_pullback", d.reasons)

    def test_signal_bar_range_limit(self):
        b = replace(bar(), low=11004)
        a = FirstBreak(1, "impulse-001", b)

        d = a.step(quote(11013), 70, context())

        self.assertFalse(d.accepted)
        self.assertIn("signal_bar_too_large", d.reasons)

    def test_ema_lag_variant(self):
        a = engine()

        ctx = replace(
            context(), ema_zone=False, ema_lag=True
        )

        d = a.step(quote(11013), 70, ctx)

        self.assertTrue(d.accepted)
        self.assertEqual(d.strategy_id, "BV010-S02.E")

    def test_unknown_ema_gate(self):
        a = engine()

        ctx = replace(
            context(), ema_zone=None, ema_lag=True
        )

        d = a.step(quote(11013), 70, ctx)

        self.assertFalse(d.accepted)
        self.assertIn("ema_context", d.reasons)

    def test_same_timestamp_later_sequence(self):
        a = engine()

        d = a.step(quote(11013, 500), 70, context())

        self.assertTrue(d.accepted)

    def test_previous_bar_updates_only_after_close(self):
        a = engine()

        for seq in range(70, 140):
            p = 11007 if seq % 2 else 11009

            self.assertIsNone(
                a.step(quote(p, 1000+seq), seq)
            )

            if seq < 139:
                self.assertEqual(a.trigger, 11013)

        self.assertEqual(a.trigger, 11010)

        d = a.step(
            quote(11010, 1140), 140, context(139)
        )

        self.assertTrue(d.accepted)
        self.assertEqual(d.signal_bar_end_seq, 139)

    def test_stale_context_rejected(self):
        a = engine()

        for seq in range(70, 140):
            a.step(quote(11009, 1000+seq), seq)

        d = a.step(
            quote(11010, 1140), 140, context(69)
        )

        self.assertFalse(d.accepted)
        self.assertIn("context_stale", d.reasons)

    def test_future_context_rejected(self):
        a = engine()

        with self.assertRaises(ValueError):
            a.step(quote(11013), 70, context(70))

        self.assertEqual(a.status, "tracking")
        self.assertEqual(a.last_seq, 69)

    def test_candle_color_not_a_gate(self):
        b = replace(bar(), open=11008, close=11010)
        a = FirstBreak(1, "impulse-001", b)

        d = a.step(quote(11013), 70, context())

        self.assertTrue(d.accepted)

    def test_retired_context_cannot_trigger(self):
        a = engine()
        a.retire()

        self.assertIsNone(
            a.step(quote(11013), 70, context())
        )

        self.assertEqual(a.status, "retired")

    def test_execution_quotes_preserved(self):
        a = engine()
        q = Quote(1000, 1.10126, 1.10134)

        d = a.step(q, 70, context())

        self.assertTrue(d.accepted)
        self.assertEqual(d.bid, q.bid)
        self.assertEqual(d.ask, q.ask)


if __name__ == "__main__":
    unittest.main()
