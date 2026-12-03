import unittest
from decimal import Decimal

from goldedge.execution import Quote

from goldedge.price_action_execution import (
    ExecutionConfig,
    SyntheticExecution,
)

from test_price_action_engine import Feed


def prepared(
    entry_latency=0,
    exit_latency=0,
    window=1000,
    slip=1,
    fee="0.2",
    direction=1,
    overlay="BV010-X02"
):
    config = ExecutionConfig(
        entry_latency_ms=entry_latency,
        exit_latency_ms=exit_latency,
        entry_window_ms=window,
        slippage_pipettes=slip,
        commission_per_side_pips=Decimal(fee),
        overlay=overlay
    )

    f = Feed(direction=direction)
    f.engine = SyntheticExecution(config)

    f.arm()

    return f


class ExecutionTests(unittest.TestCase):

    def test_signal_creates_pending_entry(self):
        f = prepared()

        f.event(11039)

        e = f.engine

        self.assertIsNotNone(e.pending_entry)
        self.assertIsNone(e.position)

        self.assertEqual(
            e.pending_entry.observed_labels,
            ("BV010-S01", "BV010-S02")
        )

    def test_next_event_market_fill(self):
        f = prepared()

        f.event(11039)

        expected_seq = f.seq

        f.event(11040)

        m = f.engine.position

        self.assertIsNotNone(m)

        self.assertEqual(
            m.fill_price, Decimal("1.10401")
        )

        self.assertEqual(
            m.fill_seq, expected_seq
        )

        self.assertIsNone(f.engine.pending_entry)

    def test_entry_latency(self):
        f = prepared(entry_latency=10)

        f.event(11039)

        f.event(11040)

        self.assertIsNone(f.engine.position)

        f.ts += 10

        f.event(11041)

        self.assertEqual(
            f.engine.position.fill_price,
            Decimal("1.10411")
        )

    def test_entry_expiry(self):
        f = prepared(window=10)

        f.event(11039)

        f.ts += 100

        f.event(11040)

        self.assertIsNone(f.engine.position)
        self.assertIsNone(f.engine.pending_entry)

        self.assertEqual(
            len(f.engine.expired_entries), 1
        )

    def test_ask_side_entry_with_spread(self):
        f = prepared()

        f.event(11039)

        f.event(11040, spread=0.8)

        self.assertAlmostEqual(
            float(f.engine.position.fill_price),
            1.10405
        )

    def test_simultaneous_signals_one_position(self):
        f = prepared()

        f.event(11039)

        f.event(11040)

        first = f.engine.position

        f.event(11041)

        self.assertIs(f.engine.position, first)

        self.assertEqual(
            len(f.engine.trades), 0
        )

    def test_target_profit_and_commission(self):
        f = prepared()

        f.event(11039)
        f.event(11040)

        f.event(11051)

        e = f.engine

        self.assertIsNone(e.position)
        self.assertEqual(len(e.trades), 1)

        t = e.trades[0]

        self.assertEqual(t.reason, "target")

        self.assertEqual(
            t.entry_price, Decimal("1.10401")
        )

        self.assertEqual(
            t.exit_price, Decimal("1.10501")
        )

        self.assertEqual(
            t.gross_pips, Decimal("10")
        )

        self.assertEqual(
            t.commission_pips, Decimal("0.4")
        )

        self.assertEqual(
            t.net_pips, Decimal("9.6")
        )

    def test_technical_exit_next_event(self):
        f = prepared()

        f.event(11039)
        f.event(11040)

        f.event(11035)

        self.assertEqual(
            f.engine.position.status,
            "exit_pending"
        )

        self.assertEqual(
            len(f.engine.trades), 0
        )

        f.event(11034)

        t = f.engine.trades[0]

        self.assertEqual(
            t.reason, "technical_tip"
        )

        self.assertEqual(
            t.exit_price, Decimal("1.10339")
        )

        self.assertEqual(
            t.gross_pips, Decimal("-6.2")
        )

        self.assertEqual(
            t.net_pips, Decimal("-6.6")
        )

    def test_exit_latency(self):
        f = prepared(exit_latency=20)

        f.event(11039)
        f.event(11040)
        f.event(11035)

        f.event(11034)

        self.assertEqual(
            len(f.engine.trades), 0
        )

        f.ts += 20

        f.event(11033)

        self.assertEqual(
            len(f.engine.trades), 1
        )

    def test_emergency_gap_can_exceed_ten_pips(self):
        f = prepared()

        f.event(11039)
        f.event(11040)

        f.event(11025)

        self.assertEqual(
            f.engine.position.exit_observation.reason,
            "emergency_stop"
        )

        f.event(11024)

        t = f.engine.trades[0]

        self.assertTrue(t.emergency_seen)
        self.assertLess(t.gross_pips, -10)

    def test_short_profit_symmetry(self):
        f = prepared(direction=-1)

        f.event(11039)
        f.event(11040)
        f.event(11051)

        t = f.engine.trades[0]

        self.assertEqual(t.intent.direction, -1)

        self.assertEqual(
            t.entry_price, Decimal("1.09599")
        )

        self.assertEqual(
            t.exit_price, Decimal("1.09499")
        )

        self.assertEqual(
            t.net_pips, Decimal("9.6")
        )

    def test_target_race_single_close(self):
        f = prepared(exit_latency=20)

        f.event(11039)
        f.event(11040)
        f.event(11035)

        f.event(11051)

        self.assertEqual(
            f.engine.trades[0].reason,
            "target_during_pending_exit"
        )

        f.ts += 100

        f.event(11034)

        self.assertEqual(
            len(f.engine.trades), 1
        )

        self.assertIsNone(f.engine.position)

    def test_emergency_cancels_target_race(self):
        f = prepared(exit_latency=20)

        f.event(11039)
        f.event(11040)
        f.event(11025)

        f.event(11051)

        self.assertEqual(
            len(f.engine.trades), 0
        )

        f.ts += 20

        f.event(11030)

        self.assertEqual(
            f.engine.trades[0].reason,
            "emergency_stop"
        )

    def test_unresolved_not_counted_as_closed(self):
        f = prepared()

        f.event(11039)
        f.event(11040)

        result = f.engine.summary()

        self.assertEqual(
            result["closed_trades"], 0
        )

        self.assertTrue(
            result["unresolved_position"]
        )

        self.assertEqual(
            result["net_pips"], Decimal("0")
        )

    def test_risk_overrun_after_entry_gap(self):
        f = prepared()

        f.event(11039)
        f.event(11055)

        self.assertTrue(
            f.engine.position.initial_risk_overrun
        )

        self.assertEqual(
            f.engine.position.tip_trigger, 11035
        )

    def test_fixed_bracket_overlay(self):
        f = prepared(overlay="BV010-X00")

        f.event(11039)
        f.event(11040)
        f.event(11035)

        self.assertIsNone(
            f.engine.position.tip_trigger
        )

        self.assertEqual(
            f.engine.position.status, "open"
        )

    def test_duplicate_sequence_rejected(self):
        f = prepared()

        f.event(11039)

        with self.assertRaises(ValueError):
            f.engine.step(
                Quote(f.ts, 1.104, 1.104),
                f.seq-1
            )

        self.assertIsNotNone(
            f.engine.pending_entry
        )

    def test_no_same_event_entry_on_zero_latency(self):
        f = prepared(entry_latency=0)

        f.event(11039)

        self.assertIsNone(f.engine.position)

        # A later sequence at the same timestamp
        # is permissible for synthetic zero latency.
        f.ts -= 1

        f.event(11040)

        self.assertIsNotNone(f.engine.position)

        self.assertEqual(
            f.engine.position.fill_ms,
            f.engine.position_intent.decision_ms
        )


if __name__ == "__main__":
    unittest.main()
