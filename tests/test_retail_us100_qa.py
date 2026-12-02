from datetime import date
import unittest

import numpy as np

from goldedge.desktop_qualification import RECORDS
from goldedge.retail_us100_qa import DIVISOR, close_inputs, session


class CashCloseQualificationTests(unittest.TestCase):
    def test_calendar_exceptions(self):
        self.assertEqual(session(date(2018, 12, 5)), "closed")
        self.assertEqual(session(date(2021, 12, 24)), "closed")
        self.assertEqual(session(date(2019, 7, 3)), "early")
        self.assertEqual(session(date(2021, 12, 31)), "full")
        with self.assertRaises(ValueError):
            session(date(2022, 1, 3))

    def test_strict_anchor_edges_ties_and_range(self):
        times = [1_799_999, *range(1_800_000, 3_600_000, 30_000),
                 3_540_499, 3_540_500, 3_590_000, 3_590_000]
        times.sort()
        records = np.zeros(len(times), dtype=RECORDS)
        records["ms"] = times
        records["bid"] = 100 * DIVISOR
        records["ask"] = 101 * DIVISOR
        records["ask"][-1] += DIVISOR
        self.assertEqual(close_inputs(records), {
            "decision_age_ms": 1, "close_age_ms": 10_000,
            "exit_delay_ms": 500, "range_points": .5})
        self.assertIsNone(close_inputs(records[[0, 1, -1]])["range_points"])
        self.assertIsNone(close_inputs(records[1:])["decision_age_ms"])
