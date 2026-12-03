import unittest
from decimal import Decimal

from goldedge.execution import Quote

from goldedge.price_action_features import Pivot

from goldedge.price_action_management import (
    StructuralExit,
)


def manager(
    direction=1,
    overlay="BV010-X02",
    anchor=None,
    trade_through=1
):
    if anchor is None:
        anchor = 10995 if direction == 1 else 11005

    return StructuralExit(
        direction=direction,
        fill_price=1.1000,
        fill_ms=1000,
        fill_seq=100,
        initial_anchor=anchor,
        anchor_known_seq=99,
        overlay=overlay,
        target_trade_through_pipettes=trade_through
    )


def quote(pips, ts=3000):
    p = pips/10000

    return Quote(ts, p, p)


def low_pivot(price=11001):
    return Pivot(
        "low", price,
        1500, 110,
        2500, 250
    )


def prime(m):
    m.step(quote(11004, 2500), 250)


class ManagementTests(unittest.TestCase):

    def test_fixed_bracket_from_actual_fill(self):
        m = StructuralExit(
            1, 1.10003, 1000, 100,
            10995, 99
        )

        self.assertEqual(
            m.target, Decimal("1.10103")
        )

        self.assertEqual(
            m.emergency, Decimal("1.09903")
        )

    def test_fixed_bracket_control(self):
        m = manager(overlay="BV010-X00")

        self.assertIsNone(m.tip_trigger)

        self.assertIsNone(
            m.step(quote(10994), 101)
        )

        self.assertEqual(m.status, "open")

    def test_target_requires_trade_through(self):
        m = manager()

        self.assertIsNone(
            m.step(
                Quote(2000, 1.10100, 1.10105),
                101
            )
        )

        e = m.step(
            Quote(2001, 1.10101, 1.10106),
            102
        )

        self.assertEqual(
            e.reason, "target_observed"
        )

    def test_target_touch_control(self):
        m = manager(trade_through=0)

        e = m.step(quote(11010), 101)

        self.assertEqual(
            e.reason, "target_observed"
        )

    def test_emergency_independent_of_chart(self):
        m = manager(anchor=10991)

        e = m.step(
            Quote(2000, 1.0990, 1.09912),
            101
        )

        self.assertEqual(e.chart_price, 10991)

        self.assertEqual(
            e.reason, "emergency_stop"
        )

    def test_technical_touch_not_breach(self):
        m = manager()

        self.assertIsNone(
            m.step(quote(10995), 101)
        )

        e = m.step(quote(10994), 102)

        self.assertEqual(
            e.reason, "technical_tip"
        )

    def test_short_technical_mirror(self):
        m = manager(direction=-1)

        self.assertEqual(m.tip_trigger, 11006)

        self.assertIsNone(
            m.step(quote(11005), 101)
        )

        e = m.step(quote(11006), 102)

        self.assertEqual(
            e.reason, "technical_tip"
        )

    def test_short_target_uses_ask(self):
        m = manager(direction=-1)

        self.assertIsNone(
            m.step(
                Quote(2000, 1.09890, 1.09902),
                101
            )
        )

        e = m.step(
            Quote(2001, 1.09890, 1.09899),
            102
        )

        self.assertEqual(
            e.reason, "target_observed"
        )

    def test_confirmed_pivot_tightens(self):
        m = manager()
        prime(m)

        target = m.target
        emergency = m.emergency

        m.step(
            quote(11004), 251,
            pivot=low_pivot(),
            meaningful=True
        )

        self.assertEqual(m.tip_anchor, 11001)
        self.assertEqual(m.tip_trigger, 11000)

        self.assertEqual(m.target, target)
        self.assertEqual(m.emergency, emergency)

        self.assertTrue(
            m.tip_updates[-1].accepted
        )

        e = m.step(quote(11000), 252)

        self.assertEqual(
            e.reason, "technical_tip"
        )

    def test_no_stop_widening(self):
        m = manager()
        prime(m)

        m.step(
            quote(11004), 251,
            pivot=low_pivot(10992),
            meaningful=True
        )

        self.assertEqual(m.tip_anchor, 10995)

        self.assertEqual(
            m.tip_updates[-1].reason,
            "not_tighter"
        )

    def test_unknown_structure_does_not_promote(self):
        m = manager()
        prime(m)

        m.step(
            quote(11004), 251,
            pivot=low_pivot()
        )

        self.assertEqual(m.tip_anchor, 10995)

        self.assertEqual(
            m.tip_updates[-1].reason,
            "structure_unqualified"
        )

    def test_future_confirmation_rejected(self):
        m = manager()

        with self.assertRaises(ValueError):
            m.step(
                quote(11004), 200,
                pivot=low_pivot(),
                meaningful=True
            )

        self.assertEqual(m.last_seq, 100)
        self.assertEqual(m.tip_anchor, 10995)

    def test_pre_entry_pivot_rejected(self):
        m = manager()
        prime(m)

        p = Pivot(
            "low", 11001,
            500, 50,
            900, 99
        )

        m.step(
            quote(11004), 251,
            pivot=p,
            meaningful=True
        )

        self.assertEqual(
            m.tip_updates[-1].reason,
            "pre_entry_pivot"
        )

    def test_existing_stop_precedes_promotion(self):
        m = manager()
        prime(m)

        e = m.step(
            quote(10994), 251,
            pivot=low_pivot(),
            meaningful=True
        )

        self.assertEqual(
            e.reason, "technical_tip"
        )

        self.assertEqual(m.tip_anchor, 10995)
        self.assertEqual(m.tip_updates, [])

    def test_initial_tip_control_does_not_trail(self):
        m = manager(overlay="BV010-X01")
        prime(m)

        m.step(
            quote(11004), 251,
            pivot=low_pivot(),
            meaningful=True
        )

        self.assertEqual(m.tip_anchor, 10995)
        self.assertEqual(m.tip_updates, [])

    def test_profit_alone_does_not_trail(self):
        m = manager()

        m.step(quote(11009), 101)
        m.step(quote(11003), 102)

        self.assertEqual(m.tip_anchor, 10995)
        self.assertEqual(m.tip_updates, [])

    def test_initial_risk_overrun_not_clipped(self):
        m = manager(anchor=10988)

        self.assertTrue(
            m.initial_risk_overrun
        )

        self.assertEqual(m.tip_trigger, 10987)

        self.assertEqual(
            m.emergency, Decimal("1.0990")
        )

    def test_exit_observation_is_one_shot(self):
        m = manager()

        first = m.step(quote(10994), 101)
        second = m.step(quote(10990), 102)

        self.assertIsNotNone(first)
        self.assertIsNone(second)

        self.assertEqual(
            m.status, "exit_pending"
        )

        self.assertEqual(
            m.exit_observation, first
        )


if __name__ == "__main__":
    unittest.main()
