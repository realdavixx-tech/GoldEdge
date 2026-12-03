import unittest

from goldedge.execution import Quote
from goldedge.price_action_context import (
    ContextTracker,
    CONTEXT_MS,
)


class Feed:

    def __init__(self, direction=1):
        self.tracker = ContextTracker()
        self.seq = 0
        self.ts = 0
        self.direction = direction

    def event(self, pips, advance=1):
        p = (
            pips if self.direction == 1
            else 22000-pips
        ) / 10000

        result = self.tracker.step(
            Quote(self.ts, p, p),
            self.seq
        )

        self.seq += 1
        self.ts += advance

        return result

    def bar(self, prices, advance=10):
        for i in range(70):
            p = prices[min(i, len(prices)-1)]
            self.event(p, advance)

    def warmup(self):
        for _ in range(100):
            self.bar([11000, 11001, 11000])
            self.ts += 60000

    def impulse(self):
        for i in range(20):
            p = 11000 + 3*i
            self.bar([p, p+3], advance=2)

    def correction(self):
        self.bar([11060, 11045])
        self.bar([11045, 11030])


def prepared(direction=1):
    f = Feed(direction)
    f.warmup()
    f.impulse()
    return f


class ContextTests(unittest.TestCase):

    def test_no_context_without_warmup(self):
        f = Feed()
        f.impulse()

        self.assertIsNone(
            f.tracker.available_impulse
        )

    def test_automatic_impulse_discovery(self):
        f = prepared()
        a = f.tracker.available_impulse

        self.assertIsNotNone(a)
        self.assertEqual(a.direction, 1)
        self.assertEqual(a.start, 11000)
        self.assertEqual(a.end, 11060)
        self.assertEqual(a.median_range, 3)

        self.assertTrue(a.strong)
        self.assertTrue(a.straight)
        self.assertTrue(a.forceful)

    def test_spike_metrics(self):
        f = prepared()
        a = f.tracker.available_impulse

        self.assertAlmostEqual(a.range_ratio, 3.0)
        self.assertAlmostEqual(a.duration_ratio, 0.2)
        self.assertEqual(a.close_location_fraction, 1.0)

    def test_pullback_starts_intrabar(self):
        f = prepared()
        original = f.tracker.available_impulse

        f.event(11060)

        self.assertIsNone(f.tracker.active_impulse)

        f.event(11056)

        self.assertEqual(
            f.tracker.active_impulse,
            original
        )

        self.assertIsNone(f.tracker.snapshot)

    def test_retracement_measured_automatically(self):
        f = prepared()
        f.correction()

        s = f.tracker.snapshot

        self.assertIsNotNone(s)
        self.assertEqual(s.pullback_bars, 2)
        self.assertAlmostEqual(s.maximum_depth, 0.5)
        self.assertAlmostEqual(s.current_depth, 0.5)
        self.assertEqual(s.efficiency, 1.0)
        self.assertTrue(s.core_pullback)

    def test_short_mirror(self):
        f = prepared(-1)
        f.correction()

        s = f.tracker.snapshot

        self.assertEqual(s.impulse.direction, -1)
        self.assertTrue(s.impulse.forceful)
        self.assertAlmostEqual(s.maximum_depth, 0.5)
        self.assertTrue(s.core_pullback)

    def test_anchors_do_not_repaint(self):
        f = prepared()
        original = f.tracker.available_impulse

        f.correction()

        self.assertEqual(
            f.tracker.snapshot.impulse,
            original
        )

        f.event(11025)

        self.assertEqual(
            f.tracker.active_impulse,
            original
        )

    def test_first_break_recorded_once(self):
        f = prepared()
        f.correction()

        self.assertIsNone(f.tracker.first_break_seq)

        f.event(11045)

        self.assertIsNone(f.tracker.first_break_seq)

        expected = f.seq
        f.event(11046)

        self.assertEqual(
            f.tracker.first_break_seq,
            expected
        )

        f.event(11047)

        self.assertEqual(
            f.tracker.first_break_seq,
            expected
        )

    def test_unknown_execution_gates_remain_unknown(self):
        f = prepared()
        f.correction()

        s = f.tracker.snapshot

        dd = s.dd_context()
        fb = s.fb_context()

        self.assertIsNone(dd.path_clear)
        self.assertIsNone(dd.stop_fit)
        self.assertIsNone(fb.path_clear)
        self.assertIsNone(fb.stop_fit)
        self.assertTrue(fb.forceful_impulse)

    def test_snapshot_is_closed_bar_only(self):
        f = prepared()
        f.correction()

        previous = f.tracker.snapshot

        f.event(11025)

        self.assertEqual(
            f.tracker.snapshot,
            previous
        )

    def test_anchor_invalidation(self):
        f = prepared()
        f.correction()

        f.event(10999)

        self.assertIsNone(f.tracker.active_impulse)
        self.assertIsNone(f.tracker.snapshot)

        self.assertEqual(
            f.tracker.last_retire_reason,
            "anchor_broken"
        )

    def test_expired_context_retired(self):
        f = prepared()
        f.correction()

        f.ts += CONTEXT_MS + 1
        f.event(11030)

        self.assertIsNone(f.tracker.active_impulse)

        self.assertEqual(
            f.tracker.last_retire_reason,
            "context_expired"
        )

    def test_extended_partial_not_frozen(self):
        f = prepared()

        f.event(11061)
        f.event(11056)

        self.assertIsNone(
            f.tracker.active_impulse
        )


if __name__ == "__main__":
    unittest.main()
