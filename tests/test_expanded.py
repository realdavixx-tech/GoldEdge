import unittest
from datetime import date
from goldedge.expanded import calendar, coverage, load_plan, read_hour


class ExpandedTests(unittest.TestCase):
    def test_frozen_calendar(self):
        rows = list(calendar(load_plan()))
        self.assertEqual(len(rows), 448)
        self.assertEqual(len({r["date"] for r in rows}), 28)
        self.assertEqual(len({r["file"] for r in rows}), 448)
        self.assertEqual(sum(r["regime"] == "pre_pandemic" for r in rows), 320)
        self.assertEqual(sum(r["regime"] == "pandemic_recovery" for r in rows), 128)
        for row in rows:
            day = date.fromisoformat(row["date"])
            self.assertEqual(day.weekday(), 1)
            self.assertTrue(8 <= day.day <= 14)

    def test_guard_rejects_changed_calendar(self):
        plan = load_plan()
        plan["years"].append(2024)
        with self.assertRaises(ValueError):
            list(calendar(plan))

    def test_timestamp_ties_preserved(self):
        data = b"timestamp_utc,bid,ask\n2015-02-10T02:00:00.123Z,1,2\n2015-02-10T02:00:00.123Z,1,3\n"
        self.assertEqual(read_hour(data, date(2015, 2, 10), 2),
                         [(123, 1.0, 2.0), (123, 1.0, 3.0)])

    def test_reject_bad_rows(self):
        for line in ("2024-02-10T02:00:00Z,1,2",
                     "2015-02-10T03:00:00Z,1,2",
                     "2015-02-10T02:00:00,1,2",
                     "2015-02-10T02:00:00Z,2,1",
                     "2015-02-10T02:00:00Z,nan,2",
                     "2015-02-10T02:00:00.000001Z,1,2"):
            with self.subTest(line=line), self.assertRaises(ValueError):
                read_hour(("timestamp_utc,bid,ask\n" + line + "\n").encode(),
                          date(2015, 2, 10), 2)

    def test_matched_regime_coverage(self):
        rows = list(calendar(load_plan()))
        for row in rows:
            row["eligible"] = row["instrument"] != "US500"
        self.assertTrue(all(not r["gate_pass"] for r in coverage(rows)))
        self.assertEqual(len(coverage(rows)), 8)
        for row in rows:
            row["eligible"] = True
        self.assertTrue(all(r["gate_pass"] for r in coverage(rows)))
