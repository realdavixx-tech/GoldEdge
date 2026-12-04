import unittest
from datetime import date
import numpy as np
from goldedge.eurusd_quote_replay import returns,reconstruct,scenario,FAMILY,BASE_EXTRA,STRESS_EXTRA,MEAN_SPREAD,STRESS_SPREAD
from goldedge.market_behavior import grid_keys

class EURUSDQuoteReplayTests(unittest.TestCase):
    def test_long_short_and_commission(self):
        e=(1.09999,1.10001,0)
        x=(1.10098,1.10102,900000)
        a=returns(1,e,x,1.1)
        b=returns(-1,e,x,1.1)
        self.assertAlmostEqual(a["gross"],.001*10000/1.1)
        self.assertAlmostEqual(a["observed_spread_price"],.00003)
        self.assertAlmostEqual(a["historical_base"],(.00097-.00011)*10000/1.1)
        self.assertAlmostEqual(b["historical_base"],(-.00103-.00011)*10000/1.1)
        self.assertAlmostEqual(a["historical_stress"],(.001-.00006-.00015)*10000/1.1)
        self.assertAlmostEqual(BASE_EXTRA*100000,11.)
        self.assertAlmostEqual(STRESS_EXTRA*100000,15.)

    def test_overlay(self):
        a=returns(1,(1.09999,1.10001,0),(1.10098,1.10102,900000),1.1)
        self.assertAlmostEqual(a["overlay_base"],(.001-MEAN_SPREAD-.00011)*10000/1.1)
        self.assertAlmostEqual(a["overlay_stress"],(.001-STRESS_SPREAD-.00015)*10000/1.1)

    def test_first_quote_and_half_open(self):
        t=np.arange(0,900000,1000,dtype=np.int64)
        b=np.full(len(t),109999,dtype=np.int64)
        a=np.full(len(t),110001,dtype=np.int64)
        bars,points=reconstruct(date(2019,1,2),0,900000,t,b,a,100000)
        self.assertEqual(bars[0]["coverage"],"ready")
        self.assertEqual(points[0],(1.09999,1.10001,0))
        self.assertEqual(bars[0]["O"],1.1)

    def test_missing_no_fill(self):
        t=np.array([20000],dtype=np.int64)
        bars,points=reconstruct(date(2019,1,2),0,900000,t,np.array([109999]),np.array([110001]),100000)
        self.assertEqual(points,{})
        self.assertNotEqual(bars[0]["coverage"],"ready")

    def test_empty_and_budget(self):
        x=scenario([],"historical",0.,0.,None)
        self.assertFalse(x["economic_flag"])
        self.assertEqual(x["p_bonferroni"],1.)
        self.assertEqual(2*len(list(grid_keys("EURUSD"))),FAMILY)

if __name__=="__main__":
    unittest.main()
