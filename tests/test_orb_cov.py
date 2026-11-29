import unittest
from collections import Counter
from datetime import date, datetime, timezone
from goldedge.orb_cov import clocks, range_state, probe, day_row, add, summary


class ORBCoverageTests(unittest.TestCase):
    def test_dst(self):
        for day,hour in ((date(2019,1,7),14),(date(2019,7,8),13)):
            (a,b,c,d),closed=clocks(day)
            dt=datetime.fromtimestamp(a/1000,timezone.utc)
            self.assertEqual((dt.hour,dt.minute),(hour,30))
            self.assertEqual((b-a,c-b,d-c),(1800000,3600000,3600000))
            self.assertFalse(closed)

    def test_range_strict_boundaries(self):
        self.assertEqual(range_state([0,100,200],[],100,200,5),
                         ("range_ready",0,100,0))
        self.assertEqual(range_state([200],[],100,200,5)[0],"empty_range")
        self.assertEqual(range_state([10101,19999],[],100,20000,10)[0],"stale_range")

    def test_range_gap(self):
        self.assertEqual(range_state([0,1000,62001,63000],[2],1000,64000,10),
                         ("range_gap",0,1000,1))
        self.assertEqual(range_state([0,62001,63000],[1],62001,64000,10)[0],"range_ready")

    def test_probe_limits(self):
        self.assertEqual(probe([1000,1250],1000,250),(1250,0))
        self.assertEqual(probe([31250],1000,250),(31250,30000))
        self.assertEqual(probe([31251],1000,250),(None,30001))
        self.assertEqual(probe([1250],1000,250,1250),(None,0))
        self.assertEqual(probe([],1000,250),(None,None))

    def test_full_day_and_empty(self):
        day=date(2019,1,7)
        (a,b,c,d),_=clocks(day)
        # Noon itself cannot satisfy the positive exit latency.
        stamps=list(range(a,d+2000,1000))
        row=day_row(day,stamps,[])
        counts=Counter()
        add(counts,row)
        self.assertTrue(summary(counts)["gate_pass"])
        self.assertEqual(row["stress_entry_available"],60)
        add(counts,day_row(day,[],[]))
        self.assertFalse(summary(counts)["gate_pass"])

    def test_post_range_gap_not_exclusion(self):
        day=date(2019,1,7)
        (a,b,c,d),_=clocks(day)
        stamps=list(range(a,b,1000))+list(range(b+120000,d+1000,1000))
        gaps=[len(range(a,b,1000))]
        row=day_row(day,stamps,gaps)
        self.assertEqual(row["range_10s"],"range_ready")
        self.assertEqual(row["observation_hold_gaps"],1)
        self.assertEqual(row["base_entry_probes"],60)
        self.assertEqual(row["base_entry_available"],58)

    def test_closure_excluded(self):
        # 2017-01-16 dated provider closure begins at 17:30 UTC,
        # after noon NY; 2018-07-04 starts 17 UTC, also after noon NY.
        # Weekend schedule is closed but runner counts weekdays only.
        day=date(2019,1,12)
        row=day_row(day,[],[])
        counts=Counter()
        add(counts,row)
        self.assertEqual(summary(counts)["reference_closed"],1)
        self.assertFalse(summary(counts)["gate_pass"])

    def test_noon_quote_is_not_exit_fill(self):
        day=date(2019,1,7)
        (a,b,c,d),_=clocks(day)
        stamps=list(range(a,d+1000,1000))
        row=day_row(day,stamps,[])
        self.assertEqual(row["range_10s"],"range_ready")
        counts=Counter()
        add(counts,row)
        for name in ("base","stress"):
            self.assertFalse(row[name+"_exit_available"])
            self.assertTrue(row[name+"_exit_censored"])
            self.assertIsNone(row[name+"_exit_delay_ms"])
        self.assertFalse(summary(counts)["gate_pass"])
