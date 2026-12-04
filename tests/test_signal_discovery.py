import unittest
from goldedge.signal_discovery import events,metrics,new_sides,friction

MARKET={"tick_size":.01,"usd_per_price_unit_per_lot":100,
        "base":{"spread":.35,"slippage":.05,"commission_usd_lot_side":3.5},
        "stress":{"spread":.7,"slippage":.1,"commission_usd_lot_side":7}}

def day(d,n=6):
    return [dict(day=d,session_bar=i+1,open_ms=i*900000,
                 close_ms=(i+1)*900000,O=100.+i,H=102.+i,L=99.+i,C=101.+i,
                 coverage="ready") for i in range(n)]

class SignalDiscoveryTests(unittest.TestCase):
    def test_next_open_not_signal_close_and_costs(self):
        rows=day("2019-01-02")
        r=events(rows,[1,0,0,0,0,0],2,MARKET)[0]
        self.assertAlmostEqual(r["gross_bps"],20000/101)
        self.assertAlmostEqual(r["base_net_bps"],(2-friction(MARKET,"base"))*10000/101)
        self.assertLess(r["stress_net_bps"],r["base_net_bps"])

    def test_missing_first_event_not_replaced(self):
        rows=day("2019-01-02",8)
        rows[1].update(O=None,H=None,L=None,C=None,coverage="empty")
        result=events(rows,[1,0,1,0,0,0,0,0],2,MARKET)
        self.assertEqual(len(result),1)
        self.assertEqual(result[0]["status"],"missing_future")
        self.assertEqual(metrics(result)["availability"],0)

    def test_never_cross_session(self):
        rows=day("2019-01-02")+day("2019-01-03")
        self.assertEqual(events(rows,[0,0,0,0,1,0]+[0]*6,1,MARKET),[])

    def test_controls_exclude_same_day(self):
        rows=sum([day(f"2019-01-{i:02}") for i in range(1,23)],[])
        sides=[1]+[0]*(len(rows)-1)
        result=events(rows,sides,1,MARKET)[0]
        self.assertEqual(result["controls"],21)
        self.assertAlmostEqual(result["excess_bps"],0)

    def test_new_signal_causal_prefix(self):
        rows=day("2019-01-02",30)
        rows[20].update(C=135.,H=136.)
        for k in ("body","three"):
            self.assertEqual(new_sides(rows,k)[:21],new_sides(rows[:21],k))
        self.assertEqual(new_sides(rows,"body")[20],1)

if __name__=="__main__":
    unittest.main()
