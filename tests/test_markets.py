import json
import lzma
import unittest
from datetime import date, timedelta
from decimal import Decimal as D

from goldedge import ledger
from goldedge.inference import holm, sign_test
from goldedge.instruments import Contract, Order, Position, account_equity, execution
from goldedge.risk import Quote
from goldedge.screen import aggregate, data_url, decode, measure, RECORD, schedule
from test_infrastructure import T, ZERO


class MarketScreen(unittest.TestCase):
    def test_dates_and_holdout(self):
        plan = json.loads((ledger.ROOT/"experiments/market-screen.json").read_text())
        dates = schedule(plan)
        self.assertEqual(len(dates), 20)
        self.assertTrue(all(d.weekday()==1 and d.day<=7 and h==15 for d,h in dates))
        for year in (2022,2024,2026):
            with self.assertRaises(ValueError):
                data_url("EURUSD",date(year,2,1),15)

    def test_decode_orders_and_crossed(self):
        self.assertEqual(decode(lzma.compress(RECORD.pack(123,100,98,1,1))),[(123,98,100)])
        for raw in (b'', b'invalid', RECORD.pack(0,97,98,1,1)):
            with self.assertRaises(ValueError):
                decode(lzma.compress(raw))

    def test_scale_invariance_and_stale_quotes(self):
        quotes = [(t,10000+t//60000,10002+t//60000) for t in range(0,3600000,1000)]
        clock = {"latency_ms":250,"max_wait_ms":5000,"max_age_ms":10000}
        base = measure(quotes,clock)
        scaled = measure([(t,b*100,a*100) for t,b,a in quotes],clock)
        self.assertTrue(base["eligible"])
        self.assertEqual(base["valid_roundtrips"],54)
        self.assertAlmostEqual(base["base_fraction"],scaled["base_fraction"])
        self.assertFalse(measure(quotes[:3],clock)["eligible"])
        self.assertGreater(base["stress_fraction"],base["base_fraction"])

    def test_common_dates_only(self):
        rows = [{"day":str(d),"instrument":s,"eligible":d==1 or s=="US100","ticks":d}
                for d in (1,2) for s in ("US100","US500")]
        days, by_symbol = aggregate(rows, ["US100","US500"])
        self.assertEqual(days,["1"])
        self.assertEqual(by_symbol["US100"]["ticks"],1)

    def test_pairwise_family(self):
        self.assertEqual(sign_test([1]*6)["p"],2/64)
        self.assertEqual(sign_test([0,0])["p"],1)
        self.assertEqual(holm({"a":.01,"b":.02,"c":.5}),{"a":.03,"b":.04,"c":.5})


class InstrumentRouting(unittest.TestCase):
    def test_cross_market_fill(self):
        order = Order("EURUSD","first","buy",T)
        later = T+timedelta(seconds=1)
        quotes = [Quote(later,D("2000"),D("2001"),"XAUUSD"),Quote(later,D("1.1"),D("1.2"),"EURUSD")]
        contract = Contract("EURUSD",D(100000),D(".01"),D(".01"),"USD",D(".0001"),"fixture")
        fill = execution(order,quotes,ZERO,D(".00001"),timedelta(seconds=2),contract=contract)
        self.assertEqual((fill["price"],fill["strategy"],fill["instrument"]),(D("1.2001"),"first","EURUSD"))

    def test_aggregate_risk_and_fx_clock(self):
        def pos(s,mult,lots,price,strat):
            c = Contract(s,D(mult),D(".1"),D(".1"),"USD",D(".00001"),"synthetic test")
            return Position(strat,c,D(lots),D(price))
        positions=[pos("EURUSD","100000",".1","1.10","trend"),pos("US500","1","-2","4000","fade")]
        marks={"EURUSD":Quote(T,D("1.099"),D("1.100"),"EURUSD"),
               "US500":Quote(T,D("3990"),D("3991"),"US500")}
        self.assertEqual(account_equity(D(100),positions,marks,{},"USD",T,ZERO),D(108))
        self.assertEqual(account_equity(D(100),positions,marks,{"USD":(T,D(".5"))},"EUR",T,ZERO),D(104))
        with self.assertRaises(ValueError):
            account_equity(D(100),positions,marks,{"USD":(T+timedelta(seconds=1),D(".5"))},"EUR",T,ZERO)
        with self.assertRaises(ValueError):
            positions[0].market_value_change(marks["US500"],D(1))

    def test_risk_size_and_net_close(self):
        contract = Contract("US100",D(3),D(".1"),D(".2"),"USD",D(".1"),"synthetic fixture")
        self.assertEqual(contract.lots_for_risk(D(10),D(10),D(1)),D(".3"))
        self.assertEqual(contract.lots_for_risk(D(4),D(10),D(1)),D(0))
        position = Position("fade",contract,D("-.3"),D(100))
        buy = Order("US100","fade","buy",T,D(".3"))
        quote = Quote(T+timedelta(seconds=1),D(95),D(96),"US100")
        fill = execution(buy,[quote],ZERO,D(0),timedelta(seconds=1),contract=contract)
        self.assertEqual(position.close_pnl(fill,D(1),D(".1"),D("-.2")),D("3.3"))
        with self.assertRaises(ValueError):
            position.close_pnl({**fill,"strategy":"other"},D(1),D(0),D(0))
