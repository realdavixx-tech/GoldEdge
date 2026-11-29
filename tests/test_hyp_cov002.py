import unittest
from collections import Counter
from datetime import date
from goldedge.hyp_cov002 import decision_times, first_in_window, slot, add, summarize, passes, HOLD, LATENCY, WINDOW

T=4000000
A=T-HOLD
E=T+LATENCY
R=E+HOLD+LATENCY


class HalfHourCoverageTests(unittest.TestCase):
    def test_clock_dst_and_weekend(self):
        self.assertEqual([d.strftime("%H:%M") for d in decision_times(date(2019,1,7))],
                         ["14:30","15:30","16:30"])
        self.assertEqual([d.strftime("%H:%M") for d in decision_times(date(2019,7,8))],
                         ["13:30","14:30","15:30"])
        self.assertEqual(list(decision_times(date(2019,1,12))),[])

    def test_strict_prior_freshness(self):
        stamps=[A-10001,A,T-1,T,E]
        self.assertEqual(slot(stamps,[],T,False,10)["reason"],"stale_endpoint")
        self.assertEqual(slot(stamps,[],T,False,60)["reason"],"joint_ready")
        self.assertEqual(slot([A,T-1,E],[],T,False,10)["reason"],"no_prior_endpoint")
        self.assertEqual(slot([A-10000,T-10000,E],[],T,False,10)["reason"],"joint_ready")

    def test_inclusive_windows_and_actual_entry_clock(self):
        self.assertEqual(first_in_window([E-1,E],E),1)
        self.assertEqual(first_in_window([E+WINDOW],E),0)
        self.assertIsNone(first_in_window([E+WINDOW+1],E))
        entry=E+WINDOW
        ready=entry+HOLD+LATENCY
        r=slot([A-1,T-1,entry,ready-1,ready+WINDOW],[],T,False,10)
        self.assertEqual(r["entry_ms"],entry)
        self.assertEqual(r["exit_ms"],ready+WINDOW)
        self.assertTrue(r["exit_available"])

    def test_late_exit_stays_missing(self):
        r=slot([A-1,T-1,E,R+WINDOW+1],[],T,False,10)
        self.assertEqual(r["reason"],"joint_ready")
        self.assertFalse(r["exit_available"])
        self.assertIsNone(r["exit_ms"])
        self.assertEqual(r["late_exit_delay_ms"],WINDOW+1)
        self.assertFalse(r["late_exit_censored"])
        c=Counter()
        add(c,r)
        s=summarize(c)
        self.assertEqual(s["exit_missing"],1)
        self.assertEqual(s["late_exit_observed"],1)
        self.assertEqual(s["max_late_exit_delay_ms"],WINDOW+1)
        self.assertFalse(passes(s))

    def test_censored_exit_and_gap_boundaries(self):
        r=slot([A-1,T-1,E],[],T,False,10)
        self.assertTrue(r["late_exit_censored"])
        self.assertIsNone(r["late_exit_delay_ms"])
        c=Counter()
        add(c,r)
        s=summarize(c)
        self.assertEqual(s["late_exit_censored"],1)
        self.assertIsNone(s["max_late_exit_delay_ms"])
        stamps=[A-2,A-1,T-1,E,R]
        self.assertFalse(slot(stamps,[1],T,False,10)["long_gap"])
        self.assertTrue(slot(stamps,[2],T,False,10)["long_gap"])
        self.assertTrue(slot(stamps,[4],T,False,10)["long_gap"])

    def test_reason_and_late_exit_partitions(self):
        c=Counter()
        for closed,stamps in [(True,[]),(False,[]),(False,[A-10001,T-1]),
                              (False,[A-1,T-1]),(False,[A-1,T-1,E,R]),
                              (False,[A-1,T-1,E,R+WINDOW+100]),
                              (False,[A-1,T-1,E])]:
            add(c,slot(stamps,[],T,closed,10))
        s=summarize(c)
        self.assertEqual(s["slots"],7)
        self.assertEqual(s["reference_open"],6)
        self.assertEqual(s["joint_ready"],3)
        self.assertEqual(s["exit_available"],1)
        self.assertEqual(s["late_exit_observed"],1)
        self.assertEqual(s["late_exit_censored"],1)
        self.assertEqual(s["max_late_exit_delay_ms"],WINDOW+100)
        self.assertFalse(passes(s))
        self.assertTrue(passes({"reference_open":2000,"joint_ready":1900,"exit_available":1881}))
        self.assertFalse(passes({"reference_open":2000,"joint_ready":1900,"exit_available":1880}))
