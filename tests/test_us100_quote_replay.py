import unittest
from datetime import date
import numpy as np
from goldedge.us100_quote_replay import returns,reconstruct,scenario,FAMILY
from goldedge.market_behavior import grid_keys

class QuoteReplayTests(unittest.TestCase):
    def test_long_short_and_asymmetric_spreads(self):
        e=(99.,101.,0)
        x=(108.,112.,900000)
        a=returns(1,e,x,100.)
        b=returns(-1,e,x,100.)
        self.assertAlmostEqual(a["gross"],1000.)
        self.assertAlmostEqual(b["gross"],-1000.)
        self.assertAlmostEqual(a["observed_spread_points"],3.)
        self.assertAlmostEqual(a["historical_base"],648.)
        self.assertAlmostEqual(b["historical_base"],-1352.)
        self.assertAlmostEqual(a["historical_stress"],298.)

    def test_overlay(self):
        a=returns(1,(99.,101.,0),(108.,112.,900000),100.)
        self.assertAlmostEqual(a["overlay_stress"],508.)

    def test_first_quote_and_half_open(self):
        t=np.arange(0,900000,1000,dtype=np.int64)
        b=np.full(len(t),9900,dtype=np.int64)
        a=np.full(len(t),10100,dtype=np.int64)
        bars,points=reconstruct(date(2019,1,2),0,900000,t,b,a,100)
        self.assertEqual(bars[0]["coverage"],"ready")
        self.assertEqual(points[0],(99.,101.,0))
        self.assertEqual(bars[0]["O"],100.)

    def test_missing_no_fill(self):
        t=np.array([20000],dtype=np.int64)
        bars,points=reconstruct(date(2019,1,2),0,900000,t,np.array([99]),np.array([101]),1)
        self.assertEqual(points,{})
        self.assertNotEqual(bars[0]["coverage"],"ready")

    def test_empty_and_budget(self):
        x=scenario([],"historical",0.,0.,None)
        self.assertFalse(x["economic_flag"])
        self.assertEqual(x["p_bonferroni"],1.)
        self.assertEqual(2*len(list(grid_keys("US100"))),FAMILY)

if __name__=="__main__":
    unittest.main()
