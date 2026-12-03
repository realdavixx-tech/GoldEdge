"""Fabricated inputs only; no provider data or private registry."""
import unittest
from datetime import date

import numpy as np

from goldedge.price_action_frequency import (
    Bar, Scanner, first_cross, signal_prices, scan_day, summarize_days, plan,
)
from goldedge.price_action_session import SessionClock


def fixture():
    clock = SessionClock(0, 5400000, 6000000, 6100000, 6200000)
    s = Scanner(clock)
    for i in range(100):
        t = i*55000
        s.close(Bar(t,t+10000,11005,11006,11004,11005))
    bars = [
        (11005,11006,11000,11002),
        (11002,11007,11002,11006),
        (11006,11011,11006,11010),
        (11010,11017,11010,11016),
        (11016,11020,11016,11020),
        (11020,11020,11010,11010),
        (11011,11012,11010,11011),
        (11011,11012,11010,11011),
    ]
    for i, ohlc in enumerate(bars):
        t = 5500000+i*1000
        s.close(Bar(t,t+100,*ohlc))
    return s


class FrequencyTests(unittest.TestCase):
    def test_midpoint_half_up_and_spread(self):
        p, s = signal_prices([1.10000,1.10004,1.10005],
                             [1.10010,1.10004,1.10005])
        self.assertEqual(p.tolist(),[11001,11000,11001])
        self.assertEqual(s.tolist(),[10,0,0])

    def test_causal_cross_before_invalidation(self):
        self.assertEqual(first_cross([10,13,4],1,13,20,5),1)
        self.assertIsNone(first_cross([10,4,13],1,13,20,5))
        self.assertIsNone(first_cross([10,21],1,13,20,5))
        self.assertEqual(first_cross([110,107,116],-1,-107,-100,-115),1)
        self.assertIsNone(first_cross([110,116,107],-1,-107,-100,-115))

    def test_confirmed_swing_and_first_break_once(self):
        s = fixture()
        self.assertEqual(s.anchor[1],100)
        t = np.array([5508000,5508001])
        s.observe(t,np.array([11011,11013]),np.array([3,3]))
        labels = [e["family"] for e in s.events if e["direction"]==1]
        self.assertEqual(labels,["DD","FB"])
        s.observe(t+2,np.array([11011,11013]),np.array([3,3]))
        self.assertEqual([e["family"] for e in s.events if e["direction"]==1],labels)
        self.assertTrue(s.swing[1].emitted_dd)
        self.assertIsNotNone(s.swing[1].first)

    def test_second_break_requires_completed_retest_and_retains_anchor(self):
        s = fixture()
        t = np.array([5508000,5508001])
        s.observe(t,np.array([11011,11013]),np.array([3,3]))
        state = s.swing[1]
        s.close(Bar(5508000,5508100,11011,11013,11011,11013))
        # A first break without a subsequent retest is not an SB.
        s.observe(t+1000,np.array([11013,11014]),np.array([3,3]))
        self.assertNotIn("SB",[e["family"] for e in s.events])
        s.close(Bar(5509000,5509100,11013,11013,11010,11011))
        # Simulate a later confirmed pullback pivot; the original
        # active swing and first-break history must survive it.
        s.anchor[1] = len(s.bars)-1
        self.assertIs(s.candidate(1)[0],state)
        s.observe(t+2000,np.array([11011,11014]),np.array([3,3]))
        self.assertIn("SB",[e["family"] for e in s.events if e["direction"]==1])

    def test_wide_spread_does_not_create_later_first_break(self):
        s = fixture()
        t = np.array([5508000,5508001])
        s.observe(t,np.array([11011,11013]),np.array([3,11]))
        self.assertFalse(s.events)
        self.assertEqual(s.counts["FB_spread_rejected"],1)
        s.observe(t+2,np.array([11011,11013]),np.array([3,3]))
        self.assertFalse(s.events)

    def test_no_context_or_missing_days_do_not_imply_trades(self):
        r = scan_day(date(2015,1,2),())
        summary = summarize_days([r])
        self.assertEqual(summary["calendar_days"],1)
        self.assertEqual(summary["missing_days"],1)
        self.assertEqual(summary["portfolio_opportunities"],0)
        self.assertIsNone(summary["opportunities_per_ready_day"])
        self.assertFalse(summary["at_least_one_per_calendar_day_on_average"])

    def test_portfolio_labels_are_not_additive(self):
        r = {"date":"2015-01-02","raw_events":1000,"ready":True,
             "signals":[{"family":"DD","author_core_depth":True},
                        {"family":"FB","author_core_depth":False}],
             "counts":{},"portfolio_opportunities":1}
        s = summarize_days([r])
        self.assertEqual(s["labels"],{"DD":1,"FB":1,"SB":0})
        self.assertEqual(s["opportunities_per_ready_day"],1)
        self.assertTrue(s["at_least_one_per_calendar_day_on_average"])
        self.assertEqual(s["active_days"],1)

    def test_fixed_plan_is_frequency_only(self):
        p = plan()
        self.assertEqual(p["trial_budget"],3)
        self.assertFalse(p["reserved_validation_allowed"])
        self.assertFalse(p["live_execution_allowed"])


if __name__=="__main__":
    unittest.main()
