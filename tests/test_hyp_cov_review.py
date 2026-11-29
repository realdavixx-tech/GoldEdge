import unittest
from goldedge.hyp_cov_review import delayed_exit
from goldedge.hyp_cov import HOLD,LATENCY

class ExitReviewTests(unittest.TestCase):
    def test_delay_bins(self):
        entry=1000000
        ready=entry+HOLD+LATENCY
        for delay,label in [(5001,"over_5_to_10s"),(10000,"over_5_to_10s"),
                            (10001,"over_10_to_30s"),(30000,"over_10_to_30s"),
                            (30001,"over_30_to_60s"),(60000,"over_30_to_60s"),
                            (60001,"over_60_to_300s"),(300000,"over_60_to_300s"),
                            (300001,"over_300s")]:
            self.assertEqual(delayed_exit([ready-1,ready+delay],entry),(delay,label))

    def test_no_later_quote(self):
        self.assertEqual(delayed_exit([1000000],1000000),(None,"no_later_same_day_quote"))

    def test_original_gate_mismatch(self):
        for delay in (0,5000):
            with self.assertRaises(ValueError):
                delayed_exit([1000000+HOLD+LATENCY+delay],1000000)
