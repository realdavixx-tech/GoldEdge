"""Synthetic tests for the frozen-label bracket screen; no historical reads."""
from datetime import date
import unittest

from goldedge.execution import Quote
from goldedge.price_action_session import SessionClock
from goldedge.price_action_bracket import Day, COSTS, trade, replay, aggregate, plan


D=date(2015,1,2)
CLOCK=SessionClock.london_discovery(D)
T=CLOCK.entry_start_ms


def q(t,b,a=None):
    return Quote(t,b/100000,(b+2 if a is None else a)/100000)


def day(*quotes):
    return Day(D,list(quotes))


def sig(t,d=1):
    return {"ts":t,"direction":d,"family":"BB","spread_pipettes":2}


class BracketTests(unittest.TestCase):
    def test_long_target_uses_later_quote_and_trade_through(self):
        x=day(q(T,110000),q(T+99,110010),q(T+100,110000),
              q(T+200,110103),q(T+300,110104))
        row,k=trade(x,0,1,COSTS[0])
        self.assertEqual(row["entry_index"],2)
        self.assertEqual(row["entry_price_pipettes"],110003)
        self.assertEqual(k,4)
        self.assertEqual(row["reason"],"target")
        self.assertEqual(row["net_usd"],95)

    def test_short_target_uses_ask(self):
        x=day(q(T,110000),q(T+100,110000),
              q(T+200,109899),q(T+300,109896))
        row,k=trade(x,0,-1,COSTS[0])
        self.assertEqual(row["entry_price_pipettes"],109999)
        self.assertEqual(k,3)
        self.assertEqual(row["net_usd"],95)

    def test_stop_delay_and_adverse_slippage(self):
        x=day(q(T,110000),q(T+100,110000),
              q(T+200,109903),q(T+249,109890),q(T+250,109880))
        row,k=trade(x,0,1,COSTS[0])
        self.assertEqual(k,4)
        self.assertEqual(row["reason"],"stop")
        self.assertEqual(row["net_usd"],-129)

    def test_gap_censors_open_position(self):
        x=day(q(T,110000),q(T+100,110000),q(T+200,110010),
              q(T+60201,110200))
        row,k=trade(x,0,1,COSTS[0])
        self.assertEqual(row["status"],"censored_position")
        self.assertNotIn("net_usd",row)
        self.assertEqual(k,2)

    def test_entry_gap_censored_and_not_zero(self):
        x=day(q(T,110000),q(T+60001,110000))
        row,k=trade(x,0,1,COSTS[0])
        self.assertEqual(row["status"],"censored_entry")

    def test_replay_busy_and_opposite_signal_tie(self):
        x=day(q(T,110000),q(T+100,110000),q(T+200,110010),
              q(T+300,110104),q(T+400,110000))
        r=replay(x,[sig(T),sig(T+200),sig(T+400),sig(T+400,-1)],COSTS[0],True)
        self.assertEqual(r["closed_trades"],1)
        self.assertEqual(r["ignored_busy"],1)
        self.assertEqual(r["ambiguous"],1)
        self.assertIsNone(r["net_usd"])
        self.assertEqual(r["observed_net_usd"],95)

    def test_missing_signal_quote_and_wrong_spread(self):
        x=day(q(T,110000))
        with self.assertRaises(ValueError):
            x.audit_signal(sig(T+1))
        with self.assertRaises(ValueError):
            x.audit_signal({**sig(T),"spread_pipettes":3})

    def test_missing_day_and_no_outcome_promotion(self):
        r=replay(day(),[],COSTS[0],False)
        self.assertFalse(r["complete"])
        self.assertIsNone(r["net_usd"])
        a=aggregate([r])
        self.assertEqual(a["complete_days"],0)
        self.assertEqual(a["closed_trades"],0)
        self.assertIsNone(a["profit_factor"])
        self.assertFalse(a["promotion_allowed"])
        self.assertEqual(plan()["trial_budget"],21)
        self.assertFalse(plan()["reserved_validation_allowed"])
        self.assertFalse(plan()["live_execution_allowed"])


if __name__=="__main__":
    unittest.main()
