"""Synthetic only; no provider data or live registry."""
import unittest
from datetime import date

import numpy as np

from goldedge.price_action_frequency import Bar
from goldedge.price_action_range_frequency import (
    block, block_side, contacts, crossing, find_range, squeeze,
    Breakout, RangeScanner, clustered, combine, summarize, scan, plan,
)
from goldedge.price_action_session import SessionClock


def bar(i, low, high, close=None):
    return Bar(i*60000,i*60000+1000,low,high,low,
               high if close is None else close)


def event(ts,family="BB",direction=1):
    return {"ts":ts,"family":family,"direction":direction}


class RangeFrequencyTests(unittest.TestCase):
    def test_compressed_block_and_side_contacts(self):
        bars=[bar(i,100+i%2,105-i%2) for i in range(6)]
        self.assertEqual(block(bars),(100,105))
        self.assertTrue(block_side(bars,1,105))
        self.assertTrue(block_side(bars,-1,-100))
        self.assertIsNone(block(bars[:5]))
        self.assertIsNone(block([bar(i,100,110) for i in range(6)]))

    def test_range_requires_independent_contacts(self):
        bars=[bar(i,100,112) if i%2==0 else bar(i,104,108)
              for i in range(20)]
        self.assertEqual(contacts(bars,1,112),10)
        self.assertEqual(contacts(bars,-1,-100),10)
        self.assertEqual(find_range(bars),(100,112))
        self.assertIsNone(find_range([bar(i,100,112) for i in range(20)]))

    def test_squeeze_requires_near_boundary_and_rising_lows(self):
        bars=[bar(i,105+i,112) for i in range(5)]
        self.assertTrue(squeeze(bars,1,112))
        self.assertFalse(squeeze(list(reversed(bars)),1,112))
        self.assertFalse(squeeze([bar(i,100,112) for i in range(5)],1,112))

    def test_crossing_is_ordered_and_invalidates(self):
        self.assertEqual(crossing([104,106,99],1,106,100),1)
        self.assertIsNone(crossing([104,100,106],1,106,100))
        self.assertEqual(crossing([102,99,106],-1,-99,-105),1)
        self.assertIsNone(crossing([102,105,99],-1,-99,-105))

    def test_arb_excursion_clock_and_invalidation(self):
        state=Breakout(1,110,100,111)
        self.assertTrue(RangeScanner._advance(state,[112,115,111],100))
        self.assertEqual(state.excursion_bar,100)
        self.assertTrue(RangeScanner._advance(state,[116,110],101))
        self.assertEqual(state.excursion_bar,100)
        self.assertFalse(RangeScanner._advance(state,[107,118],102))

    def test_arb_retest_must_follow_excursion_bar(self):
        clock=SessionClock(0,5400000,9000000,9100000,9200000)
        s=RangeScanner(clock)
        # 100 flat warm-up bars; no qualifying outer range or block.
        for i in range(100):
            s.close(bar(i,100,100))
        s.breakouts[1]=Breakout(1,100,99,105,99)
        # Same bar as excursion cannot count as completed retest.
        s.observe(np.array([6000000]),np.array([102]),np.array([3]))
        self.assertFalse(s.breakouts[1].retest)
        s.close(bar(100,100,102))
        s.observe(np.array([6060000]),np.array([103]),np.array([3]))
        self.assertIn("ARB",[e["family"] for e in s.events])

    def test_portfolio_union_not_sum(self):
        old={"date":"2015-01-02","ready":True,"raw_events":10000,
             "signals":[event(0,"DD"),event(600000,"SB")],
             "portfolio_opportunities":2}
        new={"date":"2015-01-02","ready":True,"raw_events":10000,
             "signals":[event(1000),event(300000,"RB"),event(600001,"IRB")],
             "counts":{}}
        r=combine(old,new)
        self.assertEqual(clustered(new["signals"]),2)
        self.assertEqual(r["combined_opportunities"],3)
        result=summarize([r])
        self.assertEqual(result["incremental_opportunities"],1)
        self.assertEqual(result["active_days"],1)
        self.assertTrue(result["target_ready_met"])
        self.assertEqual(result["labels"]["DD"],1)
        with self.assertRaises(ValueError):
            combine(old,{**new,"ready":False})

    def test_missing_day_and_fixed_scope(self):
        r=scan(date(2015,1,2),())
        self.assertFalse(r["ready"])
        self.assertEqual(r["signals"],[])
        self.assertEqual(plan()["trial_budget"],4)
        self.assertFalse(plan()["reserved_validation_allowed"])
        self.assertFalse(plan()["live_execution_allowed"])


if __name__=="__main__":
    unittest.main()
