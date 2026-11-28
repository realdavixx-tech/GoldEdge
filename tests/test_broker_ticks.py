import unittest
from datetime import timedelta
from goldedge.broker_ticks import START, END, EARLIEST, LATEST, eligible, quality


def tick(t, bid=1.0, ask=1.01):
    ms = int(t.timestamp() * 1000)
    return dict(time=ms // 1000, time_msc=ms, bid=bid, ask=ask)


class TickPilotTests(unittest.TestCase):
    def test_date_guard(self):
        self.assertFalse(eligible(EARLIEST - timedelta(seconds=1)))
        self.assertTrue(eligible(EARLIEST))
        self.assertTrue(eligible(LATEST))
        self.assertFalse(eligible(LATEST + timedelta(seconds=1)))
        self.assertFalse(eligible(EARLIEST.replace(tzinfo=None)))

    def test_half_open_window_and_ties(self):
        rows = [tick(START), tick(START), tick(END)]
        q = quality(rows)
        self.assertEqual(q["in_window"], 2)
        self.assertEqual(q["end_boundary"], 1)
        self.assertEqual(q["ties"], 1)
        self.assertEqual(q["max_valid_quote_gap_ms"], 3600000)
        self.assertTrue(q["engineering_gate"])

    def test_bad_quotes_and_clock(self):
        a = tick(START, bid=2, ask=1)
        b = tick(START + timedelta(seconds=1), bid=float("nan"))
        b["time"] += 1
        q = quality([a, b])
        self.assertEqual(q["invalid_quotes"], 2)
        self.assertEqual(q["clock_mismatch"], 1)
        self.assertFalse(q["engineering_gate"])

    def test_outside_and_backward(self):
        q = quality([tick(START + timedelta(seconds=1)),
                     tick(START - timedelta(seconds=1)), tick(START)])
        self.assertEqual(q["outside"], 1)
        self.assertEqual(q["backward"], 1)
        self.assertFalse(q["engineering_gate"])

    def test_empty_or_boundary_only(self):
        self.assertFalse(quality([])["engineering_gate"])
        self.assertFalse(quality([tick(END)])["engineering_gate"])
