from datetime import date,timedelta
import unittest
from goldedge.market_behavior import (features,grid_keys,SLOTS,FAMILY,score,weekly_test,scan)

MARKET={"tick_size":.01,"usd_per_price_unit_per_lot":100,
        "base":{"spread":.35,"slippage":.05,"commission_usd_lot_side":3.5},
        "stress":{"spread":.7,"slippage":.1,"commission_usd_lot_side":7}}

def fixtures(days=65):
    result=[]
    for i in range(days):
        d=date(2019,1,1)+timedelta(days=i)
        start=(d-date(1970,1,1)).days*86400000
        for j in range(12):
            a=start+j*900000
            result.append(dict(day=str(d),session_bar=j+1,open_ms=a,close_ms=a+900000,
                O=100.,H=102.,L=99.,C=101.,coverage="ready"))
    return result

class MarketBehaviorTests(unittest.TestCase):
    def test_budget(self):
        self.assertEqual(sum(2*len(list(grid_keys(s))) for s in SLOTS),FAMILY)
        self.assertEqual(FAMILY,1872)

    def test_causal_warmup_and_prefix(self):
        bars=fixtures()
        states=features(bars)
        self.assertIsNone(states[59*12+2])
        self.assertEqual(states[60*12+2],("neutral","low"))
        self.assertEqual(features(bars[:61*12]),states[:61*12])

    def test_missing_formation(self):
        bars=fixtures()
        bars[60*12].update(O=None,H=None,L=None,C=None,coverage="empty")
        self.assertIsNone(features(bars)[60*12+2])

    def test_score_missing_and_cost(self):
        result=score("XAUUSD",(15,3,"neutral","low"),1,
                     [("2019-01-02",(100.,20.)),("2019-01-03",None)],
                     {"2019":(20,40.)},MARKET)
        self.assertEqual(result["complete"],1)
        self.assertEqual(result["availability"],.5)
        self.assertEqual(result["excess_mean_bps"],18.)
        self.assertLess(result["stress_mean_bps"],result["base_mean_bps"])
        self.assertFalse(result["economic_flag"])
        self.assertEqual(result["p_bonferroni"],1.)

    def test_week_cluster_and_complete_grid(self):
        self.assertEqual(weekly_test([("2019-01-02",1.),("2019-01-03",2.)])[0],1)
        rows=scan("XAUUSD",fixtures(),MARKET)
        self.assertEqual(len(rows),378)
        self.assertTrue(any(x["events"]>0 for x in rows))
        self.assertTrue(any(x["events"]==0 for x in rows))

if __name__=="__main__":
    unittest.main()
