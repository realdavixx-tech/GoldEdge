import unittest
from dataclasses import replace
from decimal import Decimal

from goldedge.execution import Quote
from goldedge.price_action import EventBar

from goldedge.price_action_context import (
    Impulse,
    ContextSnapshot,
    CONTEXT_MS,
)

from goldedge.price_action_engine import GateRequest

from goldedge.price_action_filters import (
    contact_episodes,
    defended_obstacles,
    evaluate_gates,
    FilteredSignalEngine,
)

from test_price_action_engine import Feed


NOW = CONTEXT_MS+1000


def bar(i, high, low=None):
    if low is None:
        low = high-2

    return EventBar(
        NOW-10000+i*1000,
        NOW-9500+i*1000,
        i*70,
        i*70+69,
        low, high, low, low, 70
    )


def snapshot():
    impulse = Impulse(
        "synthetic-001", 1,
        11000, 11060,
        0, 699, NOW-10000,
        3.0, 3.0, 0.2,
        1.0, True, True, True
    )

    return ContextSnapshot(
        impulse, 1000, NOW,
        7, 0.4, 0.4,
        0.8, 0.8,
        True, True
    )


def request():
    return GateRequest(
        "BV010-S01",
        1, 11039, 11035,
        snapshot()
    )


def clean_history():
    return [
        bar(0, 11020),
        bar(1, 11021),
        bar(2, 11022)
    ]


def obstacle_history():
    return [
        bar(0, 11045),
        bar(1, 11041),
        bar(2, 11044)
    ]


def quote():
    return Quote(
        NOW+1,
        1.10386,
        1.10394
    )


class FilterTests(unittest.TestCase):

    def test_independent_contacts(self):
        self.assertEqual(
            contact_episodes(
                obstacle_history(),
                11045, 1
            ),
            2
        )

    def test_adjacent_touches_not_independent(self):
        bars = [
            bar(0, 11045),
            bar(1, 11044),
            bar(2, 11045)
        ]

        self.assertEqual(
            contact_episodes(bars, 11045, 1),
            1
        )

    def test_break_retires_old_contacts(self):
        bars = obstacle_history() + [
            bar(3, 11047)
        ]

        self.assertEqual(
            contact_episodes(bars, 11045, 1),
            0
        )

    def test_defended_obstacle_veto(self):
        result = evaluate_gates(
            request(), quote(), 1001,
            obstacle_history(), 0
        )

        self.assertFalse(result.path_clear)

        self.assertIn(
            11045, result.obstacles
        )

        self.assertIn(
            "defended_obstacle",
            result.reasons
        )

    def test_clear_path(self):
        result = evaluate_gates(
            request(), quote(), 1001,
            clean_history(), 0
        )

        self.assertTrue(result.path_clear)
        self.assertTrue(result.stop_fit)

        self.assertEqual(
            result.projected_risk_pips,
            Decimal("5.3")
        )

    def test_obstacle_beyond_target_ignored(self):
        bars = [
            bar(0, 11065),
            bar(1, 11061),
            bar(2, 11065)
        ]

        result = evaluate_gates(
            request(), quote(), 1001,
            bars, 0
        )

        self.assertTrue(result.path_clear)

    def test_short_mirror(self):
        bars = []

        for b in obstacle_history():
            bars.append(replace(
                b,
                open=22000-b.open,
                high=22000-b.low,
                low=22000-b.high,
                close=22000-b.close
            ))

        obstacles = defended_obstacles(
            bars, -1, 10962,
            Decimal("1.09606"),
            Decimal("1.09506")
        )

        self.assertIn(10955, obstacles)

    def test_unknown_coverage(self):
        result = evaluate_gates(
            request(), quote(), 1001,
            clean_history(), NOW-10000
        )

        self.assertIsNone(result.path_clear)

        self.assertIn(
            "context_coverage_unknown",
            result.reasons
        )

    def test_spread_veto(self):
        q = Quote(
            NOW+1, 1.1038, 1.1040
        )

        result = evaluate_gates(
            request(), q, 1001,
            clean_history(), 0
        )

        self.assertFalse(result.stop_fit)

        self.assertIn(
            "spread_too_wide",
            result.reasons
        )

    def test_exact_one_pip_spread(self):
        q = Quote(
            NOW+1, 1.10385, 1.10395
        )

        result = evaluate_gates(
            request(), q, 1001,
            clean_history(), 0
        )

        self.assertEqual(
            result.spread_pips,
            Decimal("1")
        )

        self.assertTrue(result.stop_fit)

    def test_excessive_stop_distance(self):
        r = replace(
            request(), invalidation=11028
        )

        result = evaluate_gates(
            r, quote(), 1001,
            clean_history(), 0
        )

        self.assertFalse(result.stop_fit)

        self.assertIn(
            "projected_risk_overrun",
            result.reasons
        )

    def test_gap_through_entry_rechecked(self):
        q = Quote(
            NOW+1, 1.1045, 1.1045
        )

        result = evaluate_gates(
            request(), q, 1001,
            clean_history(), 0
        )

        self.assertFalse(result.stop_fit)

        self.assertGreater(
            result.projected_risk_pips, 10
        )

    def test_future_obstacles_excluded(self):
        future = [
            replace(
                b,
                start_seq=1100+i*70,
                end_seq=1169+i*70
            )
            for i, b in enumerate(
                obstacle_history()
            )
        ]

        result = evaluate_gates(
            request(), quote(), 1001,
            clean_history()+future, 0
        )

        self.assertTrue(result.path_clear)

    def test_future_context_rejected(self):
        with self.assertRaises(ValueError):
            evaluate_gates(
                request(), quote(), 999,
                clean_history(), 0
            )

    def test_automatic_end_to_end_filtering(self):
        f = Feed()

        wrapper = FilteredSignalEngine()
        f.engine = wrapper

        f.arm()

        result = f.event(11039)

        self.assertIsNotNone(result.dd)
        self.assertIsNotNone(result.fb)
        self.assertTrue(result.fb.accepted)

        self.assertTrue(wrapper.gate_log)

        for gate in wrapper.gate_log:
            self.assertLessEqual(
                gate.context_seq,
                gate.seq
            )

    def test_end_to_end_spread_rejection(self):
        f = Feed()

        wrapper = FilteredSignalEngine()
        f.engine = wrapper

        f.arm()

        result = f.event(
            11039, spread=2
        )

        self.assertIsNone(result.dd)
        self.assertIsNotNone(result.fb)
        self.assertFalse(result.fb.accepted)

        self.assertIn(
            "stop_fit",
            result.fb.reasons
        )


if __name__ == "__main__":
    unittest.main()
