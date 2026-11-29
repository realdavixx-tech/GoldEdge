import unittest
from datetime import date,timedelta
from goldedge.execution import Quote
from goldedge.hyp002_core import day_signals,SCENARIOS,HOLD,ARMS
from goldedge.hyp002_runner import ScenarioRun,EquityPath,process_day,metrics,promotion
from goldedge.hyp_cov002 import decision_times

D=date(2019,1,7)
T=int(next(decision_times(D)).timestamp())*1000

def fixture(exit=True):
    qs=[Quote(T-HOLD-1,1900.,1900.2),Quote(T-1,1902.,1902.2),
        Quote(T+250,1902.,1902.2),Quote(T+500,1902.,1902.2),
        Quote(T+1000,1900.,1900.2)]
    if exit:
        qs.extend([Quote(T+HOLD+500,1903.,1903.2),
                   Quote(T+HOLD+1000,1903.,1903.2)])
    return qs

class RunnerTests(unittest.TestCase):
    def test_matched_daily_risk_and_flat(self):
        qs=fixture()
        runs={k:ScenarioRun(v) for k,v in SCENARIOS.items()}
        process_day(D,qs,list(day_signals(D,qs)),runs)
        for r in runs.values():
            self.assertEqual(r.counts["closed"],1)
            self.assertEqual(r.counts["signal"],1)
            self.assertFalse(r.issues)
            m=metrics(r,[str(D)])
            self.assertEqual(m["flat"]["net_usd"],0)
            self.assertAlmostEqual(m["long"]["net_usd"],r.records[0]["arms"]["long"]["net_closed_pnl"])
            self.assertGreater(m["long"]["worst_daily_equity_decline_usd"],20)
            self.assertGreater(m["long"]["max_observed_drawdown_usd"],20)

    def test_overnight_carry_not_discarded(self):
        qs=fixture(False)
        r=ScenarioRun(SCENARIOS["base"])
        process_day(D,qs,list(day_signals(D,qs)),{"base":r})
        self.assertIsNotNone(r.active)
        d=D+timedelta(days=1)
        q=Quote(T+86400000,1904.,1904.2)
        process_day(d,[q],list(day_signals(d,[q])),{"base":r})
        self.assertIsNone(r.active)
        self.assertEqual(r.counts["closed"],1)
        self.assertTrue(any(x["kind"]=="ny_midnight_open" for x in r.issues))
        self.assertTrue(any(x["kind"]=="overnight_trade" for x in r.issues))

    def test_terminal_open_and_overlap(self):
        qs=fixture(False)
        r=ScenarioRun(SCENARIOS["base"])
        process_day(D,qs,list(day_signals(D,qs)),{"base":r})
        row=dict(r.active_row,decision_ms=T+3600000)
        r.submit(row)
        self.assertEqual(r.counts["overlap"],1)
        r.terminal(T+7200000)
        self.assertEqual(r.records[-1]["status"],"open_unresolved")
        self.assertTrue(any(x["kind"]=="terminal_unresolved" for x in r.issues))

    def test_path_drawdown_order_and_daily_opening(self):
        p=EquityPath()
        p.day(D)
        p.mark(D,100100.)
        p.mark(D,99990.)
        self.assertEqual(p.drawdown,110.)
        self.assertEqual(p.daily[str(D)]["low"],99990.)
        self.assertEqual(p.day(D+timedelta(days=1))["opening"],99990.)

    def test_promotion_strict_thresholds_and_priority(self):
        good=dict(closed_trades=200,longs=100,shorts=100,mean_daily_usd=1.,
                  max_observed_drawdown_usd=4999.,worst_daily_equity_decline_usd=999.)
        s={k:{a:dict(good) for a in ARMS} for k in SCENARIOS}
        inf={"block_results":{"5":{a:{"paired_screen_pass":True} for a in ("reversal","continuation")}}}
        self.assertEqual(promotion(s,inf)[:2],("accepted","reversal"))
        s["stress"]["reversal"]["max_observed_drawdown_usd"]=5000.
        self.assertEqual(promotion(s,inf)[:2],("accepted","continuation"))
        s["base"]["continuation"]["mean_daily_usd"]=0.
        self.assertEqual(promotion(s,inf)[:2],("rejected",None))
        s["base"]["long"]["closed_trades"]=199
        self.assertEqual(promotion(s,inf)[:2],("inconclusive",None))
