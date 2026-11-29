import unittest
from goldedge.execution import Order, Quote, Replay


def order(**overrides):
    args=dict(decision_ms=1000,direction=1,lots=1.,contract_size=100.,
              hold_ms=1000,entry_latency_ms=100,exit_latency_ms=100,
              entry_window_ms=500,slippage_price=.05,commission_per_lot_side=2.)
    args.update(overrides)
    return Order(**args)


class ExecutionTests(unittest.TestCase):
    def test_long_costs_and_latency(self):
        r=Replay(order())
        for q in [Quote(1000,100,100.2),Quote(1099,100,100.2),Quote(1100,100,100.2),
                  Quote(2100,101,101.2),Quote(2199,101,101.2),Quote(2200,101,101.2)]:
            r.step(q)
        s=r.snapshot(2200)
        self.assertEqual(s["status"],"closed")
        self.assertEqual(s["entry"],(1100,100.25))
        self.assertEqual(s["exit"],(2200,100.95))
        self.assertAlmostEqual(s["net_closed_pnl"],66.)
        self.assertAlmostEqual(s["observed_liquidation_trough"],-34.)

    def test_short_costs(self):
        r=Replay(order(direction=-1))
        r.step(Quote(1100,100,100.2))
        r.step(Quote(2200,99,99.2))
        s=r.snapshot(2200)
        self.assertAlmostEqual(s["entry"][1],99.95)
        self.assertAlmostEqual(s["exit"][1],99.25)
        self.assertAlmostEqual(s["net_closed_pnl"],66.)

    def test_no_same_timestamp_fill_at_zero_latency(self):
        r=Replay(order(entry_latency_ms=0,exit_latency_ms=0))
        r.step(Quote(1000,100,100.2))
        self.assertEqual(r.snapshot(1000)["status"],"entry_pending")
        r.step(Quote(1001,100,100.2))
        r.step(Quote(2001,101,101.2))
        self.assertEqual(r.snapshot(2001)["status"],"open_unresolved")
        r.step(Quote(2002,101,101.2))
        self.assertEqual(r.snapshot(2002)["status"],"closed")

    def test_entry_expiry(self):
        r=Replay(order())
        self.assertEqual(r.snapshot(1600)["status"],"entry_expired")
        r.step(Quote(1601,100,100.2))
        self.assertIsNone(r.snapshot(1601)["entry"])

    def test_entry_deadline_inclusive(self):
        r=Replay(order())
        r.step(Quote(1600,100,100.2))
        self.assertEqual(r.snapshot(1600)["status"],"open_unresolved")

    def test_gap_stop_not_guaranteed(self):
        r=Replay(order(stop_distance=.5,hold_ms=10000))
        r.step(Quote(1100,100,100.2))
        r.step(Quote(1200,98,98.2))
        self.assertEqual(r.snapshot(1200)["exit_reason"],"stop_observed")
        r.step(Quote(5000,97,97.2))
        s=r.snapshot(5000)
        self.assertEqual(s["exit"],(5000,96.95))
        self.assertEqual(s["exit_wait_ms"],3800)
        self.assertAlmostEqual(s["net_closed_pnl"],-334.)

    def test_missing_exit_unresolved(self):
        r=Replay(order())
        r.step(Quote(1100,100,100.2))
        s=r.snapshot(9000)
        self.assertEqual(s["status"],"open_unresolved")
        self.assertEqual(s["exit_request_ms"],2100)
        self.assertIsNone(s["net_closed_pnl"])

    def test_prefix_invariance(self):
        r=Replay(order())
        r.step(Quote(1100,100,100.2))
        earlier=r.snapshot(1100)
        r.step(Quote(2200,101,101.2))
        self.assertEqual(earlier["status"],"open_unresolved")
        self.assertEqual(len(earlier["events"]),1)
        self.assertIsNone(earlier["exit"])

    def test_invalid_input_and_duplicate_time(self):
        with self.assertRaises(ValueError):
            Quote(0,101,100)
        with self.assertRaises(ValueError):
            order(lots=0)
        r=Replay(order())
        r.step(Quote(1100,100,100.2))
        with self.assertRaises(ValueError):
            r.step(Quote(1100,100,100.2))
