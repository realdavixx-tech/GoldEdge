import unittest
from datetime import date,timedelta
from goldedge.execution import Quote
from goldedge.hyp004_runner import decision,BreakoutRun,replay_day,summarize,promotion
from goldedge.hyp004_core import SCENARIOS
from goldedge.orb_cov import clocks,day_row
from goldedge.discovery_replay import bounds


def fixture(day):
    (a,b,c,d),_=clocks(day)
    qs=[Quote(t,1900.+i%2,1900.02+i%2) for i,t in enumerate(range(a,b,1000))]
    qs.extend([Quote(b,1902.,1902.02),Quote(b+250,1902.,1902.02),
               Quote(b+500,1902.,1902.02),Quote(d-1000,1890.,1890.02),
               Quote(d+250,1904.,1904.02),Quote(d+500,1904.,1904.02)])
    return qs


def expected(day,qs):
    stamps=[q.ts for q in qs]
    gaps=[i for i in range(1,len(stamps)) if stamps[i]-stamps[i-1]>60000]
    return {k:"" if v is None else str(v) for k,v in
            {"archive_status":"saved",**day_row(day,stamps,gaps)}.items()}


class BreakoutRunnerTests(unittest.TestCase):
    def test_reconciliation_and_gap_retention(self):
        day=date(2019,1,7)
        qs=fixture(day)
        e=expected(day,qs)
        row=decision(day,qs,"saved",e)
        self.assertEqual(row["reason"],"signal")
        self.assertGreater(row["coverage_hold_gaps"],0)
        e["range_10s"]="empty_range"
        with self.assertRaises(ValueError):
            decision(day,qs,"saved",e)

    def test_continuous_account_and_flat(self):
        day=date(2019,1,7)
        runs={k:BreakoutRun(s) for k,s in SCENARIOS.items()}
        dates=[]
        for i in range(2):
            d=day+timedelta(days=i)
            dates.append(str(d))
            qs=fixture(d)
            replay_day(d,qs,decision(d,qs,"saved",expected(d,qs)),runs)
        for r in runs.values():
            r.terminal(bounds(d)[1]-1)
            s=summarize(r,dates)
            self.assertEqual(s["breakout"]["closed_trades"],2)
            self.assertGreater(s["breakout"]["max_observed_drawdown_usd"],100)
            self.assertEqual(s["flat"]["net_usd"],0)
            self.assertEqual(s["breakout"]["net_usd"],s["long"]["net_usd"])
            self.assertFalse(r.issues)
            self.assertAlmostEqual(r.paths["breakout"].daily[dates[1]]["opening"],
                                   r.paths["breakout"].daily[dates[0]]["closing"])

    def test_missing_exit_carries(self):
        day=date(2019,1,7)
        qs=fixture(day)[:-2]
        runs={"base":BreakoutRun(SCENARIOS["base"])}
        replay_day(day,qs,decision(day,qs,"saved",expected(day,qs)),runs)
        r=runs["base"]
        self.assertIsNotNone(r.active)
        next_day=day+timedelta(days=1)
        (a,_,_,_),_=clocks(next_day)
        replay_day(next_day,[Quote(a,1880.,1880.02)],None,runs)
        r.terminal(bounds(next_day)[1]-1)
        self.assertEqual(r.counts["closed"],1)
        self.assertTrue(any(x["kind"]=="ny_midnight_open" for x in r.issues))
        self.assertTrue(any(x["kind"]=="overnight_trade" for x in r.issues))

    def test_no_trade_day(self):
        day=date(2019,1,7)
        runs={"base":BreakoutRun(SCENARIOS["base"])}
        replay_day(day,[],None,runs)
        s=summarize(runs["base"],[str(day)])
        self.assertEqual(s["breakout"]["net_usd"],0)
        self.assertEqual(s["breakout"]["closed_trades"],0)

    def test_promotion(self):
        v={"closed_trades":200,"longs":100,"shorts":100,"mean_daily_usd":1.,
           "max_observed_drawdown_usd":4999.,"worst_daily_equity_decline_usd":999.}
        s={k:{a:dict(v) for a in ("breakout","long","placebo")} for k in SCENARIOS}
        i={"blocks":{"5":{"paired_screen_pass":True}}}
        self.assertEqual(promotion(s,i,{})[0],"accepted")
        s["stress"]["breakout"]["max_observed_drawdown_usd"]=5000.
        self.assertEqual(promotion(s,i,{})[0],"rejected")
        self.assertEqual(promotion(s,i,{"base":[{"kind":"carry"}]})[0],"inconclusive")
        s["base"]["breakout"]["closed_trades"]=199
        self.assertEqual(promotion(s,i,{})[0],"inconclusive")
