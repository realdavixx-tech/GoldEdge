import unittest
from datetime import date, datetime, timezone
from goldedge.qa_clock import Stats, day_marks, previous_quote

UTC=timezone.utc

class ClockTests(unittest.TestCase):
    def test_strict_before_boundary(self):
        self.assertEqual(previous_quote([1000,2000],[10.,20.],[11.,21.],2000,None),(1000,10.,11.))
        self.assertIsNone(previous_quote([1000],[10.],[11.],1000,None))

    def test_freshness_and_histogram(self):
        s=Stats()
        for age in (1000,5000,10000,60000,60001):
            s.add(100000,(100000-age,100.,101.))
        s.add(100000,None)
        r=s.report()
        self.assertEqual(r["fresh"],{"1":1,"5":2,"10":3,"60":4})
        self.assertEqual(r["no_prior"],1)
        self.assertEqual(r["prior_older_than_60s"],1)
        self.assertEqual(r["usd"]["mean"],1.)
        self.assertEqual(sum(r["usd"]["histogram"].values()),3)

    def test_midnight_carry_and_missing_date(self):
        d=date(2019,1,8)
        mark=int(datetime(2019,1,8,tzinfo=UTC).timestamp())*1000
        carry=(mark-500,100.,101.)
        rows=list(day_marks(d,[],[],[],carry))
        self.assertEqual(len(rows),1440)
        s=Stats()
        for _,_,m,q in rows:
            s.add(m,q)
        self.assertEqual(s.report()["fresh"]["10"],1)
        self.assertEqual(s.report()["fresh"]["60"],1)

    def test_dst_sunday_opening(self):
        for d,expected in ((date(2019,3,10),120),(date(2019,11,3),60)):
            rows=list(day_marks(d,[],[],[],None))
            self.assertEqual(sum(ref=="open_reference" for _,ref,_,_ in rows),expected)
            self.assertEqual(len(rows),1440)

    def test_merge_conserves_denominator(self):
        a,b=Stats(),Stats()
        a.add(1000,(999,100.,101.))
        b.add(1000,None)
        a.merge(b)
        r=a.report()
        self.assertEqual(r["marks"],2)
        self.assertEqual(r["fresh"]["10"],1)
        self.assertEqual(r["fresh_pct"]["10"],50.)
