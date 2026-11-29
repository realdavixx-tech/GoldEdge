import unittest
from collections import Counter
from datetime import date
from goldedge.hyp_cov import decision_times,first_in_window,slot,add,summarize,passes

T=1000000
A=T-300000


class CoverageTests(unittest.TestCase):
    def test_ny_clock_dst_and_weekend(self):
        winter=list(decision_times(date(2019,1,7)))
        summer=list(decision_times(date(2019,7,8)))
        self.assertEqual(len(winter),12)
        self.assertEqual(winter[0].strftime("%H:%M"),"14:05")
        self.assertEqual(summer[0].strftime("%H:%M"),"13:05")
        self.assertEqual(summer[-1].strftime("%H:%M"),"15:50")
        self.assertEqual(list(decision_times(date(2019,1,12))),[])

    def test_strict_prior_and_age(self):
        stamps=[A-10001,A,T-1,T,T+250]
        r=slot(stamps,[],T,False,10)
        self.assertEqual(r["reason"],"stale_endpoint")
        self.assertEqual(r["start_age_ms"],10001)
        self.assertEqual(r["end_age_ms"],1)
        self.assertEqual(slot(stamps,[],T,False,60)["reason"],"joint_ready")

    def test_entry_inclusive_limits(self):
        self.assertEqual(first_in_window([T+249,T+250],T+250),1)
        self.assertEqual(first_in_window([T+5250],T+250),0)
        self.assertIsNone(first_in_window([T+5251],T+250))

    def test_exit_clock_from_actual_entry(self):
        e=T+5000
        stamps=[A-1,T-1,e,e+300249,e+300250]
        r=slot(stamps,[],T,False,10)
        self.assertEqual(r["entry_ms"],e)
        self.assertEqual(r["exit_ms"],e+300250)
        self.assertTrue(r["exit_available"])
        self.assertFalse(r["long_gap"])

    def test_missing_exit_not_removed(self):
        r=slot([A-1,T-1,T+250],[],T,False,10)
        self.assertEqual(r["reason"],"joint_ready")
        self.assertFalse(r["exit_available"])
        self.assertIsNone(r["long_gap"])
        c=Counter()
        add(c,r)
        s=summarize(c)
        self.assertEqual(s["exit_missing"],1)
        self.assertFalse(passes(s))

    def test_gap_endpoints(self):
        stamps=[A-2,A-1,T-1,T+250,T+300500]
        self.assertFalse(slot(stamps,[1],T,False,10)["long_gap"])
        self.assertTrue(slot(stamps,[2],T,False,10)["long_gap"])
        self.assertTrue(slot(stamps,[4],T,False,10)["long_gap"])

    def test_reason_partition_and_thresholds(self):
        c=Counter()
        for closed,stamps in [(True,[]),(False,[]),(False,[A-10001,T-1]),
                              (False,[A-1,T-1]),(False,[A-1,T-1,T+250,T+300500])]:
            add(c,slot(stamps,[],T,closed,10))
        s=summarize(c)
        self.assertEqual(s["slots"],5)
        self.assertEqual(s["reference_open"],4)
        self.assertEqual(s["joint_ready_pct"],25.)
        self.assertEqual(s["exit_available_pct"],100.)
        self.assertTrue(passes({"reference_open":2000,"joint_ready":1900,"exit_available":1881}))
        self.assertFalse(passes({"reference_open":2000,"joint_ready":1899,"exit_available":1899}))
        self.assertFalse(passes({"reference_open":2000,"joint_ready":1900,"exit_available":1880}))
        self.assertFalse(passes({"reference_open":0,"joint_ready":0,"exit_available":0}))
