import unittest

from decimal import Decimal
from goldedge.execution import Quote

from goldedge.price_action_filters import (
    FilteredSignalEngine,
)

from goldedge.price_action_execution import (
    ExecutionConfig,
)

from test_price_action_engine import Feed, approved
from test_price_action_execution import prepared


class AuditTests(unittest.TestCase):

    def test_stale_impulse_retired(self):
        f = Feed(approved)
        f.prepare()
        f.event(11056)

        self.assertIsNotNone(
            f.engine.context.active_impulse
        )

        f.event(11061)

        self.assertIsNone(
            f.engine.context.active_impulse
        )

        self.assertEqual(
            f.engine.context.last_retire_reason,
            "impulse_superseded"
        )

        self.assertIsNone(f.engine.dd)
        self.assertIsNone(f.engine.fb)

    def test_stale_impulse_short_mirror(self):
        f = Feed(approved, direction=-1)
        f.prepare()
        f.event(11056)
        f.event(11061)

        self.assertIsNone(
            f.engine.context.active_impulse
        )

        self.assertEqual(
            f.engine.context.last_retire_reason,
            "impulse_superseded"
        )

    def test_gap_resets_partial_bar(self):
        e = FilteredSignalEngine(
            max_gap_ms=120000
        )

        e.step(Quote(0, 1.1, 1.1), 0)

        e.step(
            Quote(120001, 1.1, 1.1),
            1
        )

        self.assertEqual(len(e.gap_log), 1)

        self.assertEqual(
            e.engine.context.builder.partial.count,
            1
        )

        self.assertEqual(
            e.coverage_start_ms, 120001
        )

    def test_gap_boundary_inclusive(self):
        e = FilteredSignalEngine(
            max_gap_ms=120000
        )

        e.step(Quote(0, 1.1, 1.1), 0)

        e.step(
            Quote(120000, 1.1, 1.1),
            1
        )

        self.assertEqual(len(e.gap_log), 0)

        self.assertEqual(
            e.engine.context.builder.partial.count,
            2
        )

    def test_gap_retires_armed_candidates(self):
        f = Feed()
        f.engine = FilteredSignalEngine()

        f.arm()

        self.assertIsNotNone(
            f.engine.engine.dd
        )

        f.ts += 120001

        result = f.event(11039)

        self.assertIsNone(result.dd)
        self.assertIsNone(result.fb)

        self.assertIsNone(
            f.engine.engine.dd
        )

        self.assertEqual(
            len(f.engine.history), 0
        )

        self.assertFalse(
            f.engine.engine.context.features.ema.ready
        )

    def test_pending_entry_censored_across_gap(self):
        f = prepared()

        f.event(11039)

        self.assertIsNotNone(
            f.engine.pending_entry
        )

        f.ts += 120001
        f.event(11040)

        self.assertIsNone(
            f.engine.pending_entry
        )

        self.assertIsNone(
            f.engine.position
        )

        self.assertEqual(
            len(f.engine.censored_entries), 1
        )

        self.assertEqual(
            len(f.engine.trades), 0
        )

    def test_open_position_censored_not_fake_profit(self):
        f = prepared()

        f.event(11039)
        f.event(11040)

        f.ts += 120001

        # A favorable quote after missing data
        # must not become an assumed winner.
        f.event(11051)

        self.assertIsNone(
            f.engine.position
        )

        result = f.engine.summary()

        self.assertEqual(
            result["censored_positions"], 1
        )

        self.assertEqual(
            result["closed_trades"], 0
        )

        self.assertEqual(
            result["net_pips"], Decimal("0")
        )

    def test_pending_exit_censored_across_gap(self):
        f = prepared()

        f.event(11039)
        f.event(11040)
        f.event(11035)

        f.ts += 120001
        f.event(11034)

        record = f.engine.censored_positions[0]

        self.assertEqual(
            record.pending_exit_reason,
            "technical_tip"
        )

        self.assertEqual(
            len(f.engine.trades), 0
        )

    def test_gap_threshold_must_be_positive(self):
        with self.assertRaises(ValueError):
            ExecutionConfig(
                0, 0, 1000, 1,
                Decimal("0.2"),
                max_gap_ms=0
            )

    def test_invalid_sequence_does_not_reset_state(self):
        e = FilteredSignalEngine()

        e.step(Quote(0, 1.1, 1.1), 0)

        with self.assertRaises(ValueError):
            e.step(
                Quote(120001, 1.1, 1.1),
                0
            )

        self.assertEqual(len(e.gap_log), 0)

        self.assertEqual(
            e.engine.context.builder.partial.count,
            1
        )


if __name__ == "__main__":
    unittest.main()
