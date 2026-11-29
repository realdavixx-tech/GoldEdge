import unittest
from goldedge.signal_clock import SignalClock, ClockSpec
from goldedge.account_replay import AccountReplay, EntryGuard
from goldedge.execution import Order, Quote


def driver(strategy=lambda h:1, history=1, age=150, end=1400):
    return SignalClock(AccountReplay(1000.,EntryGuard(2.,100.)),
        ClockSpec(1000,end,100,age,history),
        Order(0,1,1.,100.,100,0,0,50,0.,0.),strategy)


def q(t,p=100.):
    return Quote(t,p,p+.2)


class SignalClockTests(unittest.TestCase):
    def test_strict_boundary_and_fill(self):
        seen=[]
        d=driver(lambda h: seen.append(h[-1]) or 1)
        d.run([q(999),q(1000,110),q(1001,101),q(1102,102)])
        self.assertEqual(seen[0].quote_ts,999)
        self.assertEqual(d.account.trades[0]["entry"],(1001,101.2))

    def test_stale_resets_warmup(self):
        d=driver(history=2,age=30)
        r=d.run([q(990),q(1090),q(1290)])
        self.assertEqual([x["status"] for x in r["decisions"]],
                         ["warmup","submitted","stale","warmup"])

    def test_no_prior_and_flat(self):
        d=driver(lambda h:0)
        r=d.run([q(1000),q(1190)])
        self.assertEqual(r["decisions"][0]["status"],"no_prior")
        self.assertEqual(r["decisions"][1]["status"],"flat_signal")
        self.assertEqual(r["account"]["counts"]["submitted"],0)

    def test_future_append_prefix(self):
        quotes=[q(990),q(1010),q(1090),q(1120),q(1190),q(1210),q(1300)]
        a=driver().run(quotes[:3],as_of_ms=1100)
        b=driver().run(quotes,as_of_ms=1100)
        self.assertEqual(a,b)
        full=driver().run(quotes)
        self.assertEqual(a["decisions"],full["decisions"][:2])

    def test_terminal_no_fabricated_exit(self):
        d=driver(end=1100)
        r=d.run([q(990),q(1001)])
        self.assertEqual(len(r["decisions"]),1)
        self.assertEqual(r["account"]["active"]["status"],"open_unresolved")

    def test_invalid_signal_and_order(self):
        with self.assertRaises(ValueError):
            driver(lambda h:2).run([q(990)])
        with self.assertRaises(ValueError):
            driver().run([q(990),q(989)])

    def test_one_shot(self):
        d=driver()
        d.run([])
        with self.assertRaises(ValueError):
            d.run([])

    def test_overlap_rejected(self):
        r=driver().run([q(990),q(1001),q(1090),q(1100)])
        self.assertEqual(r["decisions"][1]["status"],"rejected")
