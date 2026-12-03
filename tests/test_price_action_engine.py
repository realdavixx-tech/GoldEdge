import unittest

from goldedge.execution import Quote

from goldedge.price_action_engine import (
    SignalEngine,
)


def approved(request):
    return True, True


class Feed:

    def __init__(self, provider=None, direction=1):
        self.engine = SignalEngine(provider)
        self.direction = direction
        self.seq = 0
        self.ts = 0

    def event(self, pips, advance=1, spread=0):
        p = (
            pips if self.direction == 1
            else 22000-pips
        ) / 10000

        half = spread / 20000

        q = Quote(
            self.ts,
            p-half,
            p+half
        )

        result = self.engine.step(q, self.seq)

        self.seq += 1
        self.ts += advance

        return result

    def bar(self, prices, advance=10):
        for i in range(70):
            result = self.event(
                prices[min(i, len(prices)-1)],
                advance
            )

        return result

    def prepare(self):
        for _ in range(100):
            self.bar([11000, 11001, 11000])
            self.ts += 60000

        for i in range(20):
            p = 11000+3*i
            self.bar([p, p+3], advance=2)

    def correction(self):
        for a, b in (
            (11060, 11055),
            (11055, 11050),
            (11050, 11045),
            (11045, 11040),
            (11040, 11036),
        ):
            self.bar([a, b])

    def doji(self):
        return self.bar(
            [11036, 11038, 11036]
        )

    def arm(self):
        self.prepare()
        self.correction()
        self.doji()
        self.doji()


class SignalEngineTests(unittest.TestCase):

    def test_automatic_dual_signal(self):
        f = Feed(approved)
        f.arm()

        self.assertIsNotNone(f.engine.dd)
        self.assertIsNotNone(f.engine.fb)

        self.assertEqual(
            f.engine.dd.candidate.trigger,
            11039
        )

        result = f.event(11039)

        self.assertIsNotNone(result.dd)
        self.assertIsNotNone(result.fb)
        self.assertTrue(result.fb.accepted)

        self.assertEqual(
            result.dd.candidate.strategy_id,
            "BV010-S01"
        )

        self.assertEqual(
            result.fb.strategy_id,
            "BV010-S02"
        )

        self.assertEqual(
            result.dd.seq, result.fb.seq
        )

    def test_unknown_gates_block_acceptance(self):
        f = Feed()
        f.arm()

        self.assertIsNone(f.engine.dd)

        result = f.event(11039)

        self.assertIsNone(result.dd)
        self.assertFalse(result.fb.accepted)

        self.assertIn(
            "path_clear", result.fb.reasons
        )

        self.assertIn(
            "stop_fit", result.fb.reasons
        )

    def test_single_doji_does_not_arm(self):
        f = Feed(approved)
        f.prepare()
        f.correction()
        f.doji()

        self.assertIsNone(f.engine.dd)

        f.doji()

        self.assertIsNotNone(f.engine.dd)

    def test_group_replacement(self):
        f = Feed(approved)
        f.arm()

        original = f.engine.dd.candidate

        f.doji()

        replacement = f.engine.dd.candidate

        self.assertEqual(original.group_size, 2)
        self.assertEqual(replacement.group_size, 3)

        self.assertGreater(
            replacement.armed_seq,
            original.armed_seq
        )

    def test_early_first_break_consumed(self):
        f = Feed(approved)
        f.prepare()

        f.bar([11060, 11055])
        f.bar([11055, 11050])

        result = f.event(11056)

        self.assertIsNotNone(result.fb)
        self.assertFalse(result.fb.accepted)

        self.assertIn(
            "substantial_pullback",
            result.fb.reasons
        )

        result = f.event(11057)

        self.assertIsNone(result.fb)

        self.assertEqual(
            f.engine.fb.status,
            "rejected"
        )

    def test_short_mirror(self):
        f = Feed(approved, direction=-1)
        f.arm()

        result = f.event(11039)

        self.assertIsNotNone(result.dd)
        self.assertTrue(result.fb.accepted)

        self.assertEqual(
            result.dd.candidate.direction, -1
        )

        self.assertEqual(
            result.dd.signal_price, 10961
        )

    def test_no_duplicate_signals(self):
        f = Feed(approved)
        f.arm()

        first = f.event(11039)
        second = f.event(11040)

        self.assertIsNotNone(first.dd)
        self.assertIsNotNone(first.fb)

        self.assertIsNone(second.dd)
        self.assertIsNone(second.fb)

    def test_anchor_break_cancels_detectors(self):
        f = Feed(approved)
        f.arm()

        result = f.event(10999)

        self.assertIsNone(result.dd)
        self.assertIsNone(result.fb)

        self.assertIsNone(f.engine.dd)
        self.assertIsNone(f.engine.fb)

        self.assertIsNone(
            f.engine.context.active_impulse
        )

    def test_gate_revocation_before_trigger(self):
        allowed = [True]

        def provider(request):
            return allowed[0], allowed[0]

        f = Feed(provider)
        f.arm()

        self.assertIsNotNone(f.engine.dd)

        allowed[0] = False

        result = f.event(11039)

        self.assertIsNone(result.dd)
        self.assertFalse(result.fb.accepted)

    def test_signal_on_bar_closing_event(self):
        f = Feed(approved)
        f.arm()

        for _ in range(69):
            result = f.event(11036)

            self.assertIsNone(result.dd)
            self.assertIsNone(result.fb)

        result = f.event(11039)

        self.assertIsNotNone(result.dd)
        self.assertTrue(result.fb.accepted)

        self.assertLess(
            result.dd.candidate.armed_seq,
            result.dd.seq
        )

        self.assertLess(
            result.fb.signal_bar_end_seq,
            result.fb.seq
        )

    def test_context_known_before_crossing(self):
        requests = []

        def provider(request):
            requests.append(request)
            return True, True

        f = Feed(provider)
        f.arm()

        result = f.event(11039)

        self.assertTrue(result.fb.accepted)

        self.assertTrue(requests)

        for request in requests:
            self.assertLess(
                request.snapshot.as_of_seq,
                result.fb.seq
            )

    def test_raw_execution_quote_preserved(self):
        f = Feed(approved)
        f.arm()

        result = f.event(
            11039, spread=0.8
        )

        self.assertIsNotNone(result.dd)
        self.assertTrue(result.fb.accepted)

        self.assertAlmostEqual(
            result.dd.bid, 1.10386
        )

        self.assertAlmostEqual(
            result.dd.ask, 1.10394
        )

        self.assertEqual(
            result.dd.bid,
            result.fb.bid
        )

        self.assertEqual(
            result.dd.ask,
            result.fb.ask
        )


if __name__ == "__main__":
    unittest.main()
