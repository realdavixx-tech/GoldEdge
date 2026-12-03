import unittest
from dataclasses import replace

from test_price_action_execution import prepared


def configured(
    emergency_latency=0,
    exit_latency=20
):
    f = prepared(exit_latency=exit_latency)

    f.engine.config = replace(
        f.engine.config,
        emergency_latency_ms=emergency_latency
    )

    return f


class ExecutionRaceTests(unittest.TestCase):

    def test_independent_emergency_clock(self):
        f = configured()

        f.event(11039)
        f.event(11040)

        # Technical exit has 20 ms latency.
        f.event(11035)

        # Emergency protection has zero latency.
        f.event(11025)

        self.assertEqual(len(f.engine.trades), 0)

        f.event(11024)

        t = f.engine.trades[0]

        self.assertEqual(t.reason, "emergency_stop")
        self.assertTrue(t.emergency_seen)

        self.assertIsNotNone(t.emergency_trigger)
        self.assertLess(
            t.emergency_trigger.seq,
            t.exit_seq
        )

    def test_emergency_wins_exact_timing_tie(self):
        f = configured(
            emergency_latency=19,
            exit_latency=20
        )

        f.event(11039)
        f.event(11040)
        f.event(11035)
        f.event(11025)

        f.ts += 20
        f.event(11024)

        self.assertEqual(
            f.engine.trades[0].reason,
            "emergency_stop"
        )

    def test_earlier_technical_request_wins(self):
        f = configured(
            emergency_latency=50,
            exit_latency=20
        )

        f.event(11039)
        f.event(11040)
        f.event(11035)
        f.event(11025)

        f.ts += 20
        f.event(11024)

        t = f.engine.trades[0]

        self.assertEqual(t.reason, "technical_tip")
        self.assertTrue(t.emergency_seen)
        self.assertIsNotNone(t.emergency_trigger)

        f.ts += 100
        f.event(11023)

        self.assertEqual(len(f.engine.trades), 1)

    def test_emergency_cannot_fill_same_event(self):
        f = configured()

        f.event(11039)
        f.event(11040)
        f.event(11025)

        self.assertEqual(len(f.engine.trades), 0)

        self.assertEqual(
            f.engine.position.status,
            "exit_pending"
        )

        f.event(11024)

        self.assertEqual(len(f.engine.trades), 1)

    def test_entry_invalidation_during_latency(self):
        f = prepared(entry_latency=20)

        f.event(11039)

        intent = f.engine.pending_entry
        expected_seq = f.seq

        f.event(11034)

        mark = f.engine.entry_invalidations[
            intent.decision_seq
        ]

        self.assertEqual(mark.seq, expected_seq)
        self.assertEqual(mark.chart_price, 11034)

        self.assertIsNotNone(f.engine.pending_entry)

        f.event(11033)

        # Preserve the first invalidation.
        self.assertEqual(
            f.engine.entry_invalidations[
                intent.decision_seq
            ],
            mark
        )

        f.ts += 20
        f.event(11040)

        self.assertIsNotNone(f.engine.position)

        f.event(11051)

        self.assertEqual(
            f.engine.trades[0].entry_invalidation,
            mark
        )

    def test_invalidation_on_fill_quote(self):
        f = prepared()

        f.event(11039)
        f.event(11035)

        self.assertEqual(
            f.engine.position.status,
            "exit_pending"
        )

        f.event(11034)

        t = f.engine.trades[0]

        self.assertEqual(t.reason, "technical_tip")

        self.assertEqual(
            t.entry_invalidation.seq,
            t.entry_seq
        )

    def test_short_entry_invalidation(self):
        f = prepared(
            direction=-1,
            entry_latency=20
        )

        f.event(11039)

        intent = f.engine.pending_entry

        f.event(11034)

        mark = f.engine.entry_invalidations[
            intent.decision_seq
        ]

        self.assertEqual(mark.chart_price, 10966)
        self.assertIsNotNone(f.engine.pending_entry)

    def test_expired_entry_preserves_invalidation(self):
        f = prepared(
            entry_latency=20,
            window=10
        )

        f.event(11039)
        f.event(11034)

        f.ts += 100
        f.event(11040)

        self.assertEqual(
            len(f.engine.expired_entries), 1
        )

        self.assertEqual(
            len(f.engine.entry_invalidations), 1
        )

        self.assertIsNone(f.engine.position)

    def test_anchor_touch_not_invalidation(self):
        f = prepared(entry_latency=20)

        f.event(11039)
        f.event(11036)

        self.assertEqual(
            len(f.engine.entry_invalidations), 0
        )

    def test_invalid_emergency_latency(self):
        f = prepared()

        for value in (-1, True, 1.5):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    replace(
                        f.engine.config,
                        emergency_latency_ms=value
                    )


if __name__ == "__main__":
    unittest.main()
