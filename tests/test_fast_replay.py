import unittest
from datetime import date,timedelta,datetime,timezone
from goldedge.execution import Quote,Replay
from goldedge.hyp002_core import make_order,SCENARIOS,HOLD,scenario_quote
from goldedge.hyp_cov002 import decision_times
from goldedge.fast_replay import rounded_price,widened_prices,LocalDayCache,clear_caches
from goldedge.hyp002_runner import local_date
from goldedge.benchmark_replay import fixture,compare


class PerformanceEquivalenceTests(unittest.TestCase):
    def test_complete_synthetic_paths(self):
        out=compare(fixture(8,30))
        self.assertGreater(out["scenarios"]["base"]["counts"]["closed"],0)
        self.assertGreater(out["scenarios"]["stress"]["mark_rows"],0)
        self.assertFalse(out["scenarios"]["base"]["issues"])

    def test_diverse_price_equivalence(self):
        out=compare(fixture(2,100,"diverse"))
        self.assertGreater(out["scenarios"]["base"]["mark_rows"],0)

    def test_price_boundaries_and_stress(self):
        clear_caches()
        for x in (1899.99,1900.,1900.001,1900.005,1900.009,1900.01,1900.019,1900.025):
            for spread in (.001,.009,.01,.123,.375):
                q=Quote(0,x,x+spread)
                for scenario in SCENARIOS.values():
                    adjusted=scenario_quote(q,scenario)
                    if scenario.spread_multiplier==2:
                        self.assertEqual(widened_prices(q.bid,q.ask,2),(adjusted.bid,adjusted.ask))
                    for side in (-1,1):
                        r=Replay(make_order(0,side,scenario))
                        raw=adjusted.ask if side==1 else adjusted.bid
                        self.assertEqual(rounded_price(raw,side,scenario.slippage,.01),r.side_price(adjusted,side))
        self.assertGreater(rounded_price.cache_info().currsize,0)

    def test_dst_and_midnight_cache(self):
        cache=LocalDayCache()
        for start in (datetime(2019,3,9,tzinfo=timezone.utc),datetime(2019,11,2,tzinfo=timezone.utc)):
            for h in range(72):
                t=int((start+timedelta(hours=h)).timestamp())*1000
                for dt in (t,t+1,t+3599999):
                    self.assertEqual(cache.get(dt),local_date(dt))

    def test_gap_and_carry_across_midnight(self):
        d=date(2019,1,7)
        t=int(next(decision_times(d)).timestamp())*1000
        first=[Quote(t-HOLD-1,1900.,1900.2),Quote(t-1,1902.,1902.2),
               Quote(t+250,1902.,1902.2),Quote(t+500,1902.,1902.2)]
        next_day=d+timedelta(days=1)
        second=[Quote(t+86400000,1903.,1903.2)]
        out=compare([(d,first),(next_day,second)])
        for s in out["scenarios"].values():
            self.assertEqual(s["counts"]["closed"],1)
            self.assertTrue(any(i["kind"]=="ny_midnight_open" for i in s["issues"]))
            self.assertTrue(s["records"][0]["long_gap_during_replay"])

    def test_entry_expiry_and_unresolved(self):
        d=date(2019,1,7)
        t=int(next(decision_times(d)).timestamp())*1000
        prior=[Quote(t-HOLD-1,1900.,1900.2),Quote(t-1,1902.,1902.2)]
        expired=compare([(d,prior+[Quote(t+30501,1902.,1902.2)])])
        for s in expired["scenarios"].values():
            self.assertEqual(s["counts"]["entry_expired"],1)
        unresolved=compare([(d,prior+[Quote(t+500,1902.,1902.2)])])
        for s in unresolved["scenarios"].values():
            self.assertTrue(any(i["kind"]=="terminal_unresolved" for i in s["issues"]))
            self.assertEqual(s["records"][-1]["status"],"open_unresolved")
