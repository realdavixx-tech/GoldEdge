from datetime import date, datetime
import unittest
from unittest.mock import patch

from goldedge.retail_trend_qa import audit_rows, gap_counts, quote_ages


class TrendQualificationTests(unittest.TestCase):
    def test_strict_prior_and_boundary_tick(self):
        self.assertEqual(quote_ages([99, 100, 120], 100), (1, 0))
        self.assertEqual(quote_ages([100], 100), (None, 0))
        self.assertEqual(quote_ages([99], 100), (1, None))

    def test_reset_through_dst_and_missing_days(self):
        def ms(iso):
            return int(datetime.fromisoformat(iso).timestamp() * 1000)

        days = (date(2021, 3, 27), date(2021, 3, 28), date(2021, 3, 29))
        snapshots = [("saved", [ms("2021-03-27T22:59:59+00:00")], []),
                     ("weekend_empty_unverified", [], []),
                     ("saved", [ms("2021-03-29T00:00:00+00:00")], [])]
        with patch("goldedge.retail_trend_qa.DAYS", days), patch(
                "goldedge.retail_trend_qa.stamps_for_day", side_effect=snapshots):
            first, second, final = audit_rows(None, None)
        self.assertEqual(first["prague_prior_age_ms"], 1000)
        self.assertEqual(first["prague_next_wait_ms"], 25 * 3_600_000)
        self.assertTrue(second["prague_reset"].endswith("+02:00"))
        self.assertEqual(second["prague_prior_age_ms"], 23 * 3_600_000 + 1000)
        self.assertEqual(second["prague_next_wait_ms"], 2 * 3_600_000)
        self.assertIsNone(final["prague_next_wait_ms"])

    def test_gap_counts_keep_reference_and_residual(self):
        gap = {"seconds": 300, "outside_reference_schedule_seconds": 61,
               "reference_schedule_overlap_seconds": {"regular_weekend_candidate": 239}}
        result = gap_counts({"intraday_inventory": [], "cross_day_inventory": [gap],
                             "missing_days_with_reference_open_seconds": 1})
        self.assertEqual(result["cross_day_inventory_residual_open_over_60s"], 1)
        self.assertEqual(result["weekend_candidates_with_residual_over_60s"], 1)
