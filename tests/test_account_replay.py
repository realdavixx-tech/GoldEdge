import unittest
from goldedge.account_replay import AccountReplay, EntryGuard
from goldedge.execution import Order, Quote


def order(t,**kw):
    fields=dict(decision_ms=t,direction=1,lots=1.,contract_size=100.,
                hold_ms=1000,entry_latency_ms=100,exit_latency_ms=100,
                entry_window_ms=500,slippage_price=.05,commission_per_lot_side=2.)
    fields.update(kw)
    return Order(**fields)


class AccountTests(unittest.TestCase):
    def account(self,floor=900):
        return AccountReplay(1000.,EntryGuard(2.,floor))

    def test_two_trades_and_no_double_booking(self):
        a=self.account()
        self.assertTrue(a.submit(order(1000)))
        a.quote(Quote(1100,100,100.2))
        self.assertAlmostEqual(a.snapshot()["observed_floating_pnl"],-34.)
        self.assertFalse(a.submit(order(1200)))
        a.quote(Quote(2200,101,101.2))
        self.assertAlmostEqual(a.balance,1066.)
        self.assertTrue(a.submit(order(2200,direction=-1)))
        a.quote(Quote(2300,101,101.2))
        a.quote(Quote(3400,100,100.2))
        self.assertAlmostEqual(a.balance,1132.)
        a.advance(4000)
        self.assertAlmostEqual(a.balance,1132.)
        self.assertEqual(a.snapshot()["counts"],dict(submitted=3,accepted=2,rejected=1,expired=0,closed=2))
        self.assertEqual(len(a.trades),2)

    def test_guard_latches_on_floating_loss(self):
        a=self.account()
        a.submit(order(1000))
        a.quote(Quote(1100,100,100.2))
        a.quote(Quote(1200,98,98.2))
        self.assertTrue(a.breached)
        self.assertAlmostEqual(a.balance,1000.)
        self.assertAlmostEqual(a.equity,766.)
        self.assertAlmostEqual(a.max_drawdown,234.)
        a.quote(Quote(2200,101,101.2))
        self.assertAlmostEqual(a.balance,1066.)
        self.assertFalse(a.submit(order(2300)))
        self.assertEqual(a.events[-1]["reason"],"guard_latched")

    def test_lot_cap(self):
        a=self.account()
        self.assertFalse(a.submit(order(1000,lots=3.)))
        self.assertEqual(a.events[-1]["reason"],"lot_cap")
        self.assertIsNone(a.snapshot()["active"])

    def test_expiry_without_quote(self):
        a=self.account()
        a.submit(order(1000))
        a.advance(1600)
        self.assertEqual(a.snapshot()["counts"]["expired"],1)
        self.assertTrue(a.submit(order(1600)))
        a.quote(Quote(1700,100,100.2))
        self.assertIsNotNone(a.snapshot()["active"]["entry"])

    def test_deadline_quote_before_advance(self):
        a=self.account()
        a.submit(order(1000))
        a.quote(Quote(1600,100,100.2))
        a.advance(1600)
        self.assertEqual(a.snapshot()["active"]["status"],"open_unresolved")

    def test_missing_exit_blocks_next_trade(self):
        a=self.account()
        a.submit(order(1000))
        a.quote(Quote(1100,100,100.2))
        a.advance(9000)
        self.assertFalse(a.submit(order(9000)))
        s=a.snapshot()
        self.assertEqual(s["active"]["status"],"open_unresolved")
        self.assertIsNone(s["active"]["net_closed_pnl"])
        self.assertEqual(s["last_quote_ms"],1100)
        self.assertAlmostEqual(s["observed_liquidation_equity"],966.)

    def test_event_order_and_prefix(self):
        a=self.account()
        a.quote(Quote(1000,100,100.2))
        a.submit(order(1000))
        before=a.snapshot()
        with self.assertRaises(ValueError):
            a.quote(Quote(1000,100,100.2))
        with self.assertRaises(ValueError):
            a.advance(999)
        a.quote(Quote(1100,100,100.2))
        a.quote(Quote(2200,101,101.2))
        self.assertEqual(before["active"]["status"],"entry_pending")
        self.assertEqual(before["counts"]["closed"],0)
        self.assertEqual(a.snapshot()["counts"]["closed"],1)

    def test_peak_drawdown_across_trades(self):
        a=self.account(floor=100.)
        a.submit(order(1000))
        a.quote(Quote(1100,100,100.2))
        a.quote(Quote(2200,101,101.2))
        a.submit(order(2300))
        a.quote(Quote(2400,101,101.2))
        a.quote(Quote(3500,100,100.2))
        self.assertAlmostEqual(a.peak,1066.)
        self.assertAlmostEqual(a.max_drawdown,134.)
        self.assertAlmostEqual(a.balance,932.)
