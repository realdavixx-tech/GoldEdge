import unittest
from datetime import date
from goldedge.execution import Quote,Order
from goldedge.hyp004_core import RangeSignal,NoonReplay,MatchedBreakout,SCENARIOS
from goldedge.hyp004_stats import bootstrap


def quote(t,p):
    return Quote(t,p,p)


def ready_signal():
    s=RangeSignal(date(2019,1,7))
    for i,t in enumerate(range(s.start,s.end,1000)):
        s.step(quote(t,1900.+i%2))
    return s


def replay(t=1000,cutoff=50000,noon=100000,latency=250):
    return NoonReplay(Order(t,1,.1,100.,1,latency,latency,30000,.05,3.5,
                            tick_size=.01),cutoff,noon)


class BreakoutCoreTests(unittest.TestCase):
    def test_first_strict_crossing(self):
        s=ready_signal()
        self.assertIsNone(s.step(quote(s.end,1901.)))
        row=s.step(quote(s.end+1,1902.))
        self.assertEqual(row["directions"]["breakout"],1)
        self.assertIsNone(s.step(quote(s.end+2,1890.)))
        self.assertEqual(s.terminal(s.cutoff),row)

    def test_short_and_cutoff(self):
        s=ready_signal()
        self.assertEqual(s.step(quote(s.end,1899.))["directions"]["breakout"],-1)
        s=ready_signal()
        self.assertIsNone(s.step(quote(s.cutoff,1905.)))
        self.assertEqual(s.terminal(s.cutoff)["reason"],"no_signal")

    def test_empty_gap_zero_width(self):
        s=RangeSignal(date(2019,1,7))
        self.assertEqual(s.terminal(s.cutoff)["reason"],"empty_range")
        s=RangeSignal(date(2019,1,7))
        s.step(quote(s.start,1900.))
        s.step(quote(s.end-1,1901.))
        self.assertEqual(s.terminal(s.cutoff)["reason"],"range_gap")
        s=RangeSignal(date(2019,1,7))
        for t in range(s.start,s.end,1000):
            s.step(quote(t,1900.))
        self.assertEqual(s.terminal(s.cutoff)["reason"],"zero_width")

    def test_absolute_noon_exit(self):
        r=replay()
        r.step(quote(1250,1900.))
        r.step(quote(50000,1901.))
        self.assertIsNone(r.snapshot(50000)["exit_request_ms"])
        r.step(quote(100000,1902.))
        self.assertIsNone(r.exit)
        r.step(quote(100249,1902.))
        self.assertIsNone(r.exit)
        r.step(quote(100250,1902.))
        self.assertEqual(r.exit[0],100250)
        self.assertEqual(r.snapshot(100250)["exit_request_ms"],100000)

    def test_entry_inclusive_deadline(self):
        r=replay()
        self.assertEqual(r.snapshot(31250)["status"],"entry_pending")
        r.step(quote(31250,1900.))
        self.assertIsNotNone(r.entry)
        r=replay()
        r.step(quote(31251,1900.))
        self.assertTrue(r.expired)

    def test_cutoff_exclusive(self):
        r=replay(t=49750)
        r.step(quote(50000,1900.))
        self.assertTrue(r.expired)
        self.assertIsNone(r.entry)

    def test_late_exit_not_fabricated(self):
        r=replay()
        r.step(quote(1250,1900.))
        s=r.snapshot(200000)
        self.assertEqual(s["status"],"open_unresolved")
        self.assertEqual(s["exit_request_ms"],100000)
        r.step(quote(300000,1890.))
        self.assertEqual(r.exit[0],300000)

    def test_matched_clocks_and_scenario_expiry(self):
        s=ready_signal()
        t=s.cutoff-300
        row=s.step(quote(t,1902.))
        base=MatchedBreakout(row,SCENARIOS["base"])
        stress=MatchedBreakout(row,SCENARIOS["stress"])
        for m in (base,stress):
            m.step(quote(t,1902.))
            m.step(quote(t+250,1902.))
            m.step(quote(s.cutoff,1903.))
            m.step(quote(s.noon+500,1904.))
        self.assertEqual(base.snapshot(s.noon+500)["status"],"closed")
        self.assertEqual(stress.snapshot(s.noon+500)["status"],"entry_expired")

    def test_prefix_invariance(self):
        a,b=ready_signal(),ready_signal()
        row=a.step(quote(a.end,1902.))
        self.assertEqual(row,b.step(quote(b.end,1902.)))
        b.step(quote(b.end+1,1800.))
        self.assertEqual(row,b.terminal(b.cutoff))


class BreakoutStatsTests(unittest.TestCase):
    def test_constant_null_and_alternative(self):
        self.assertEqual(bootstrap([2.5]*21,5,199)["p_one_sided"],1.)
        r=bootstrap([5.]*21,5,199)
        self.assertEqual(r["lower_95_usd"],5.)
        self.assertEqual(r["p_one_sided"],.005)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            bootstrap([float("nan")],1,10)
        with self.assertRaises(ValueError):
            bootstrap([1.],2,10)

    def test_deterministic_partial_block(self):
        v=list(range(23))
        self.assertEqual(bootstrap(v,5,199),bootstrap(v,5,199))
