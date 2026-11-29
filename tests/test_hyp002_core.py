import unittest
from datetime import date
from hashlib import sha256
from goldedge.execution import Quote
from goldedge.hyp002_core import signal,day_signals,scenario_quote,make_order,MatchedOrders,SCENARIOS,HOLD

T=4000000
A=T-HOLD

def impulse():
    return signal(T,Quote(A-1,1900.,1900.2),Quote(T-1,1902.,1902.2))


class HypCoreTests(unittest.TestCase):
    def test_direction_and_placebo(self):
        row=impulse()
        self.assertEqual(row["reason"],"signal")
        self.assertEqual(row["directions"]["reversal"],-1)
        self.assertEqual(row["directions"]["continuation"],1)
        self.assertEqual(row["directions"]["long"],1)
        self.assertEqual(row["directions"]["placebo"],1 if sha256(f"HYP-002:4317:{T}".encode("ascii")).digest()[0]%2==0 else -1)

    def test_abstention_and_strict_causality(self):
        q=Quote(T-1,1900.,1900.2)
        self.assertEqual(signal(T,None,q)["reason"],"no_prior_endpoint")
        self.assertEqual(signal(T,Quote(A-10001,1900.,1900.2),q)["reason"],"stale_endpoint")
        self.assertEqual(signal(T,Quote(A-1,1900.,1900.2),q)["reason"],"no_signal")
        self.assertEqual(signal(T,None,None,True)["reason"],"reference_closed")
        with self.assertRaises(ValueError):
            signal(T,Quote(A,1900.,1900.2),q)
        with self.assertRaises(ValueError):
            signal(T,Quote(A-1,1900.,1900.2),Quote(T,1900.,1900.2))

    def test_day_prefix_independent_of_future(self):
        from goldedge.hyp_cov002 import decision_times
        d=date(2019,1,7)
        t=int(next(decision_times(d)).timestamp())*1000
        qs=[Quote(t-HOLD-1,1900.,1900.2),Quote(t-1,1902.,1902.2)]
        a=list(day_signals(d,qs))[0]
        b=list(day_signals(d,qs+[Quote(t,1800.,1800.2),Quote(t+1,1700.,1700.2)]))[0]
        self.assertEqual(a,b)

    def test_spread_widening(self):
        q=Quote(T,1900.001,1900.102)
        a=scenario_quote(q,SCENARIOS["stress"])
        self.assertAlmostEqual(a.ask-a.bid,2*(q.ask-q.bid))
        self.assertAlmostEqual(a.ask+a.bid,q.ask+q.bid)

    def test_rounded_base_execution_and_mark(self):
        m=MatchedOrders(impulse(),SCENARIOS["base"])
        entry=T+250
        m.step(Quote(T,1900.001,1900.102))
        m.step(Quote(entry,1900.001,1900.102))
        s=m.snapshot(entry)
        self.assertEqual(s["status"],"open_unresolved")
        self.assertEqual(s["arms"]["long"]["entry"][1],1900.16)
        self.assertEqual(s["arms"]["reversal"]["entry"][1],1899.95)
        self.assertAlmostEqual(s["arms"]["long"]["last_observed_liquidation_pnl"],-2.8)
        m.step(Quote(entry+HOLD+249,1901.001,1901.102))
        m.step(Quote(entry+HOLD+250,1901.001,1901.102))
        s=m.snapshot(entry+HOLD+250)
        self.assertEqual(s["status"],"closed")
        self.assertEqual(s["arms"]["long"]["exit"][1],1900.95)
        self.assertAlmostEqual(s["arms"]["long"]["net_closed_pnl"],7.2)
        self.assertAlmostEqual(s["arms"]["long"]["gross_usd"],7.9)

    def test_late_exit_not_cancelled(self):
        m=MatchedOrders(impulse(),SCENARIOS["stress"])
        entry=T+500
        m.step(Quote(entry,1900.,1900.2))
        self.assertEqual(m.snapshot(entry+HOLD+60000)["status"],"open_unresolved")
        m.step(Quote(entry+HOLD+60001,1901.,1901.2))
        self.assertEqual(m.snapshot(entry+HOLD+60001)["status"],"closed")
        self.assertTrue(m.long_gap)

    def test_expired_entry_and_no_stop(self):
        m=MatchedOrders(impulse(),SCENARIOS["base"])
        m.step(Quote(T+30251,1900.,1900.2))
        self.assertEqual(m.snapshot(T+30251)["status"],"entry_expired")
        self.assertIsNone(make_order(T,1,SCENARIOS["base"]).stop_distance)
