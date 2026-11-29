import importlib.util
import unittest
from datetime import datetime, timezone
from goldedge.qa_spreads import quantiles, labels, london, profile_frame, group_summary, CAP


class SpreadMethodTests(unittest.TestCase):
    def test_histogram_quantiles(self):
        q=quantiles({0:50,2:40,CAP:10},0.01)
        self.assertEqual(q["p50"],[0.,0.01])
        self.assertEqual(q["p90"],[0.02,0.03])
        self.assertEqual(q["p99"],[100.,None])

    def test_dst_mismatch_weeks(self):
        t=datetime(2019,3,15,13,tzinfo=timezone.utc)
        self.assertEqual(labels(t)["ny_hour"],"09")
        self.assertEqual(labels(t)["london_hour"],"13")
        self.assertEqual(labels(t)["session"],"overlap")
        self.assertEqual(london(datetime(2019,3,31,1,tzinfo=timezone.utc)).hour,2)
        self.assertEqual(london(datetime(2019,10,27,1,tzinfo=timezone.utc)).hour,1)


@unittest.skipUnless(importlib.util.find_spec("polars"),"Polars runtime required")
class SpreadFrameTests(unittest.TestCase):
    def test_count_weighting_and_gap_exclusion(self):
        import polars as pl
        ts=[datetime.fromisoformat(t) for t in (
            "2019-01-07T00:00:00+00:00","2019-01-07T00:00:01+00:00",
            "2019-01-07T00:02:00+00:00","2019-01-07T01:00:00+00:00")]
        df=pl.DataFrame({"timestamp_utc":ts,"bid":[100.,100.,101.,100.],
                         "ask":[100.,101.,102.,104.],"bid_volume":[1.,1.,1.,5.],
                         "ask_volume":[2.,2.,2.,6.]}).with_columns(
                             pl.col("timestamp_utc").cast(pl.Datetime("ms","UTC")))
        rows=profile_frame(df,pl)
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]["rv_pairs"],1)
        self.assertEqual(rows[1]["rv_pairs"],0)
        self.assertEqual(rows[0]["zero_spread"],1)
        g=group_summary(rows)
        self.assertEqual(g["quotes"],4)
        self.assertAlmostEqual(g["usd"]["mean"],1.5)
        self.assertEqual(g["bid_volume"]["mean"],2.)
        self.assertEqual(sum(g["usd"]["histogram"].values()),4)

    def test_negative_spread_rejected(self):
        import polars as pl
        df=pl.DataFrame({"timestamp_utc":[datetime(2019,1,1,tzinfo=timezone.utc)],
                         "bid":[101.],"ask":[100.],"bid_volume":[1.],"ask_volume":[1.]}).with_columns(
                             pl.col("timestamp_utc").cast(pl.Datetime("ms","UTC")))
        with self.assertRaisesRegex(ValueError,"Negative spread"):
            profile_frame(df,pl)
