import unittest
import math
from datetime import date, datetime, timezone
from goldedge.behav import Distribution, Group, blocks, nearest_rank, HORIZONS, AGES

UTC=timezone.utc

class BehaviourTests(unittest.TestCase):
    def test_rank_and_distribution(self):
        self.assertEqual(nearest_rank([1,2,3,4],50),2)
        self.assertEqual(nearest_rank([1,2,3,4],99),4)
        d=Distribution()
        for m,v in enumerate([1.,-1.,1.,-1.]):
            d.add(date(2019,1,8),5*m,5,v)
        r=d.report()
        self.assertEqual(r["count"],4)
        self.assertEqual(r["adjacent_pairs"],3)
        self.assertAlmostEqual(r["adjacent_pearson"],-1.)
        self.assertEqual(r["mean"],0.)
        self.assertEqual(r["positive_fraction"],.5)
        self.assertEqual(r["rms"],1.)

    def test_adjacency_does_not_bridge(self):
        d=Distribution()
        day=date(2019,1,8)
        for a,m,v in [(day,0,1.),(day,10,2.),(day,15,3.),(date(2019,1,9),20,4.)]:
            d.add(a,m,5,v)
        self.assertEqual(d.report()["adjacent_pairs"],1)
        self.assertIsNone(d.report()["adjacent_pearson"])

    def test_endpoints_strict_and_gap(self):
        day=date(2019,1,8)
        origin=int(datetime(2019,1,8,tzinfo=UTC).timestamp())*1000
        start=60*60000
        end=start+5*60000
        stamps=[origin+start-1000,origin+start,origin+end-1000,origin+end]
        mids=[100.,200.,101.,500.]
        rs={(h,m,a):(reason,v,gap) for h,m,a,_,reason,v,gap in blocks(day,stamps,mids,[2])}
        reason,v,gap=rs[5,60,10]
        self.assertEqual(reason,"valid")
        self.assertAlmostEqual(v,10000*math.log(101/100))
        self.assertTrue(gap)
        self.assertEqual(rs[5,0,10][0],"no_prior_endpoint")
        self.assertEqual(rs[5,65,10][0],"stale_endpoint")
        self.assertEqual(rs[5,1315,10][0],"reference_closed")
        self.assertEqual(rs[5,1435,10][0],"midnight_omitted")

    def test_age_sensitivity_and_gap_before_start(self):
        day=date(2019,1,8)
        origin=int(datetime(2019,1,8,tzinfo=UTC).timestamp())*1000
        s=60*60000
        stamps=[origin+s-100000,origin+s-8000]
        stamps.extend(origin+s+k*60000-1000 for k in range(1,6))
        # First minute gap is 67 seconds; gap ending at start endpoint is excluded.
        mids=[100.]*len(stamps)
        rs={(h,m,a):(reason,v,gap) for h,m,a,_,reason,v,gap in blocks(day,stamps,mids,[1,2])}
        self.assertEqual(rs[5,60,5][0],"stale_endpoint")
        self.assertEqual(rs[5,60,10],("valid",0.,True))
        self.assertEqual(rs[5,60,60],("valid",0.,True))
        clean={(h,m,a):(reason,v,gap) for h,m,a,_,reason,v,gap in blocks(day,stamps,mids,[1])}
        self.assertEqual(clean[5,60,10],("valid",0.,False))

    def test_empty_day_and_denominators(self):
        day=date(2019,1,8)
        groups={}
        for h,m,a,_,reason,v,gap in blocks(day,[],[],[]):
            groups.setdefault((h,a),Group()).add(day,m,h,reason,v,gap)
        for h in HORIZONS:
            for a in AGES:
                r=groups[h,a].report()
                self.assertEqual(r["calendar_aligned_blocks"],1440//h)
                self.assertEqual(r["same_day_blocks"],1440//h-1)
                self.assertEqual(r["midnight_omitted"],1)
                self.assertEqual(r["no_long_gap"]["count"],0)

    def test_subset_counts_and_adjacency(self):
        g=Group()
        d=date(2019,1,8)
        for m,gap in [(5,False),(10,True),(15,False)]:
            g.add(d,m,5,"valid",1.,gap)
        r=g.report()
        self.assertEqual(r["endpoint_valid"]["count"],3)
        self.assertEqual(r["endpoint_valid"]["adjacent_pairs"],2)
        self.assertEqual(r["no_long_gap"]["count"],2)
        self.assertEqual(r["no_long_gap"]["adjacent_pairs"],0)
