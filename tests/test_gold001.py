import json
import unittest
from goldedge.gold001 import PLAN, calendar, coverage
from goldedge.expanded import calendar as market_calendar, load_plan


class Gold001Tests(unittest.TestCase):
    def test_disjoint_calendar(self):
        rows=list(calendar(json.loads(PLAN.read_text(encoding="utf-8"))))
        self.assertEqual(len(rows),112)
        self.assertEqual(len({r["date"] for r in rows}),28)
        self.assertEqual(len({r["file"] for r in rows}),112)
        self.assertFalse({r["date"] for r in rows} & {r["date"] for r in market_calendar(load_plan())})
        self.assertEqual(rows[0]["date"],"2015-01-21")
        self.assertEqual(rows[-1]["date"],"2021-10-20")

    def test_missing_counts_in_denominator(self):
        rows=list(calendar(json.loads(PLAN.read_text(encoding="utf-8"))))
        self.assertEqual(len(coverage(rows)),8)
        self.assertFalse(any(g["gate_pass"] for g in coverage(rows)))
        for row in rows:
            row["eligible"]=True
        self.assertTrue(all(g["gate_pass"] for g in coverage(rows)))
        for row in rows:
            if row["regime"]=="pandemic_recovery" and row["hour_utc"]==2:
                row["eligible"]=False
        self.assertEqual(sum(g["gate_pass"] for g in coverage(rows)),7)
