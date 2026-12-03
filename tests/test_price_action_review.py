"""Adversarial regression fixtures from the PR 102 follow-up review."""
import unittest

from goldedge.execution import Quote
from goldedge.price_action_features import PriceActionFeatures, Pivot
from goldedge.price_action_management import StructuralExit

from test_price_action_engine import Feed, approved
from test_price_action_execution import prepared
from test_price_action_features import bar


class ReviewRegressionTests(unittest.TestCase):

    def test_deep_intrabar_retracement_consumes_first_break(self):
        for direction in (1, -1):
            with self.subTest(direction=direction):
                f = Feed(approved, direction=direction)
                f.arm()
                self.assertTrue(f.engine.context.snapshot.core_pullback)
                f.event(11010)
                result = f.event(11039)
                self.assertIsNone(result.dd)
                self.assertIsNotNone(result.fb)
                self.assertFalse(result.fb.accepted)
                self.assertIn("substantial_pullback", result.fb.reasons)
                self.assertEqual(f.engine.fb.status, "rejected")
                self.assertIsNone(f.event(11040).fb)

    def test_deep_intrabar_retracement_on_closing_crossing(self):
        for direction in (1, -1):
            with self.subTest(direction=direction):
                f = Feed(approved, direction=direction)
                f.arm()
                for _ in range(68):
                    f.event(11036)
                f.event(11010)
                result = f.event(11039)
                self.assertIsNotNone(result.fb)
                self.assertFalse(result.fb.accepted)
                self.assertIn("substantial_pullback", result.fb.reasons)

    def test_exact_maximum_retracement_boundary_allowed(self):
        for direction in (1, -1):
            with self.subTest(direction=direction):
                f = Feed(approved, direction=direction)
                f.arm()
                f.event(11024)  # 36/60 = 60% maximum excursion
                result = f.event(11039)
                self.assertTrue(result.fb.accepted)

    def confirmed_pivot(self, direction):
        features = PriceActionFeatures()
        for i, p in enumerate([11005, 11004, 11001, 11003, 11005]):
            price = p if direction == 1 else 22000-p
            pivots = features.step(bar(i, price))
        self.assertEqual(len(pivots), 1)
        p = pivots[0]
        self.assertEqual(p.occurrence_bar_start_seq, 140)
        self.assertEqual(p.occurrence_seq, 209)
        self.assertEqual(p.confirmed_seq, 349)
        return p

    def check_pivot_promotion(self, direction, fill_seq, expected):
        p = self.confirmed_pivot(direction)
        m = StructuralExit(
            direction, 1.1000, 1500 if fill_seq == 139 else 2200,
            fill_seq, 10995 if direction == 1 else 11005,
            fill_seq-1
        )
        price = 1.1005 if direction == 1 else 1.0995
        m.step(Quote(4500, price, price), 349)
        m.step(Quote(4501, price, price), 350,
               pivot=p, meaningful=True)
        self.assertEqual(m.tip_updates[-1].accepted, expected)
        if expected:
            self.assertEqual(m.tip_anchor, p.price)
        else:
            self.assertEqual(m.tip_updates[-1].reason,
                             "entry_straddling_pivot")

    def test_entry_straddling_pivot_rejected(self):
        for direction in (1, -1):
            with self.subTest(direction=direction):
                self.check_pivot_promotion(direction, 175, False)

    def test_wholly_post_entry_pivot_accepted(self):
        for direction in (1, -1):
            with self.subTest(direction=direction):
                self.check_pivot_promotion(direction, 139, True)

    def test_target_competes_with_eligible_technical_exit(self):
        for direction in (1, -1):
            with self.subTest(direction=direction):
                f = prepared(exit_latency=20, direction=direction)
                f.event(11039)
                f.event(11040)
                f.event(11035)
                observation = f.engine.position.exit_observation
                f.ts += 20
                f.event(11051)
                t = f.engine.trades[0]
                self.assertEqual(t.reason, "target_during_pending_exit")
                self.assertEqual(t.competing_market_exit, "technical_tip")
                self.assertEqual(t.exit_observation, observation)
                f.event(11034)
                self.assertEqual(len(f.engine.trades), 1)

    def test_target_during_latency_not_eligible_competition(self):
        f = prepared(exit_latency=20)
        f.event(11039)
        f.event(11040)
        f.event(11035)
        f.event(11051)
        t = f.engine.trades[0]
        self.assertEqual(t.reason, "target_during_pending_exit")
        self.assertIsNone(t.competing_market_exit)

    def position_with_promotion(self):
        f = prepared()
        f.event(11039)
        f.event(11040)
        occurrence_seq, occurrence_ms = f.seq, f.ts
        f.event(11042)
        confirmation_seq, confirmation_ms = f.seq, f.ts
        f.event(11044)
        p = Pivot("low", 11042, occurrence_ms, occurrence_seq,
                  confirmation_ms, confirmation_seq)
        # Inject a previously confirmed synthetic point to isolate
        # record retention from the independent pivot detector.
        f.engine.known_pivot = lambda: p
        f.event(11044)
        f.engine.known_pivot = lambda: None
        m = f.engine.position
        self.assertTrue(m.tip_updates[-1].accepted)
        self.assertEqual(m.tip_trigger, 11041)
        return f, m

    def test_closed_trade_retains_structural_audit(self):
        f, m = self.position_with_promotion()
        updates = tuple(m.tip_updates)
        f.event(11041)
        observation = m.exit_observation
        f.event(11040)
        t = f.engine.trades[0]
        self.assertEqual(t.tip_updates, updates)
        self.assertEqual(t.initial_tip_trigger, 11035)
        self.assertEqual(t.final_tip_trigger, 11041)
        self.assertEqual(t.exit_observation, observation)
        self.assertIsNone(f.engine.position)

    def test_gap_censored_position_retains_structural_audit(self):
        f, m = self.position_with_promotion()
        f.event(11041)
        observation = m.exit_observation
        f.ts += 120001
        f.event(11051)
        record = f.engine.censored_positions[0]
        self.assertEqual(record.tip_updates, tuple(m.tip_updates))
        self.assertEqual(record.initial_tip_trigger, 11035)
        self.assertEqual(record.final_tip_trigger, 11041)
        self.assertEqual(record.exit_observation, observation)
        self.assertEqual(len(f.engine.trades), 0)


if __name__ == "__main__":
    unittest.main()
