"""Invented quote fixtures only. No local market data or registry access."""
from dataclasses import replace
import unittest
from goldedge.execution import Quote, Order
from goldedge.hyp002_core import SCENARIOS, scenario_quote
from goldedge.retail_replay import (
    BracketReplay, CachedBracketReplay, WithdrawalFormation, closing_demand,
    risk_lots, rounded_distance, stressed_friction,
)


def order(direction=1, latency=250, distance=1.):
    return Order(1000,direction,.10,100.,1,latency,latency,30000,.05,3.5,
                 stop_distance=distance,tick_size=.01)


def formation(displaced=1992.):
    f = WithdrawalFormation(0,1800000)
    f.observe(Quote(0,2000.,2000.20))
    f.observe(Quote(1000,1999.20,2000.20))
    for t in range(30000,1800000,30000):
        f.observe(Quote(t,displaced,displaced+.20))
    f.observe(Quote(1799000,displaced,displaced+.20))
    return f


class RetailPrimitivesTests(unittest.TestCase):
    def test_gold_signal_and_cost_screen(self):
        row = formation().seal()
        self.assertEqual(row["direction"],1)
        self.assertEqual(row["reason"],"signal")
        self.assertAlmostEqual(row["distance"],3.95)
        self.assertEqual(formation(1998.).seal()["reason"],"cost_screen")

    def test_formation_strict_prior_and_gap(self):
        f = formation()
        with self.assertRaises(ValueError):
            f.observe(Quote(1800000,1992.,1992.2))
        f = WithdrawalFormation(0,1800000)
        f.observe(Quote(0,2000.,2000.2))
        f.observe(Quote(1799000,1992.,1992.2))
        self.assertEqual(f.seal()["reason"],"formation_gap")

    def test_closing_direction_and_screen(self):
        r = closing_demand(100000,Quote(99999,10099.4,10100.6),
                           50000,Quote(49999,9999.4,10000.6),[30.]*20)
        self.assertEqual(r["direction"],1)
        self.assertEqual(r["distance"],30.)
        self.assertEqual(closing_demand(100000,Quote(99999,10099.4,10100.6),
                           50000,Quote(49999,9999.4,10000.6),[10.]*20)["reason"],
                         "cost_screen")

    def test_exact_cost_and_size(self):
        self.assertEqual(float(stressed_friction(.20,100)),.76)
        self.assertEqual(rounded_distance(1.001,.01),1.01)
        self.assertEqual(risk_lots(100,3.04,100,.01,.01,100,.01,.1,7),.24)
        self.assertEqual(risk_lots(1,3.04,100,.01,.01,100,.01,.1,7),0.)

    def test_target_delay_and_no_favorable_overshoot(self):
        r = BracketReplay(order(),10000,1.)
        r.step(Quote(1250,99.8,100.))
        r.step(Quote(1500,101.2,101.4))
        self.assertIsNone(r.exit)
        r.step(Quote(1749,101.5,101.7))
        self.assertIsNone(r.exit)
        r.step(Quote(1750,101.5,101.7))
        self.assertEqual(r.exit,(1750,101.05))
        self.assertEqual(r.reason,"target_observed")

    def test_stop_gap_and_late_exit(self):
        r = BracketReplay(order(),10000,1.)
        for q in (Quote(1250,99.8,100.),Quote(2000,98.,98.2),
                  Quote(2500,97.,97.2)):
            r.step(q)
        self.assertEqual(r.exit,(2500,96.95))
        self.assertLess(r.net(r.exit[1]),-30.)
        self.assertEqual(r.reason,"stop_observed")

    def test_short_target_can_deteriorate(self):
        r = BracketReplay(order(-1),10000,1.)
        for q in (Quote(1250,100.,100.2),Quote(1500,98.5,98.7),
                  Quote(1750,99.5,99.7)):
            r.step(q)
        self.assertEqual(r.exit,(1750,99.75))
        self.assertEqual(r.reason,"target_observed")

    def test_absolute_exit_and_pending(self):
        r = BracketReplay(order(),10000)
        r.step(Quote(1250,99.8,100.))
        self.assertIsNone(r.snapshot(9000)["exit_request_ms"])
        self.assertEqual(r.snapshot(10000)["exit_request_ms"],10000)
        self.assertEqual(r.snapshot(10000)["status"],"open_unresolved")
        r.step(Quote(11000,100.2,100.4))
        self.assertEqual(r.exit,(11000,100.15))

    def test_entry_deadline(self):
        a,b = BracketReplay(order(),50000),BracketReplay(order(),50000)
        a.step(Quote(31000,99.8,100.))
        b.step(Quote(31001,99.8,100.))
        self.assertIsNotNone(a.entry)
        self.assertTrue(b.expired)

    def test_cached_matches_reference(self):
        for d in (-1,1):
            a,b = (cls(order(d),10000,1.) for cls in
                   (BracketReplay,CachedBracketReplay))
            for q in (Quote(1250,99.8,100.),Quote(1500,100.2,100.4),
                      Quote(2000,101.2,101.4),Quote(2250,101.4,101.6),
                      Quote(11000,100.,100.2)):
                a.step(q)
                b.step(q)
                self.assertEqual(a.snapshot(q.ts),b.snapshot(q.ts))

    def test_cached_equivalence_across_costs_and_exit_paths(self):
        tapes = {
            "stop_observed": [(1500, 100.), (2000, 98.), (3100, 96.937)],
            "target_observed": [(1500, 100.), (2000, 102.), (3100, 103.063)],
            "scheduled": [(1500, 100.), (10000, 100.), (15000, 99.937)],
            "expired": [(32000, 100.)],
            "no_service": [(1500, 100.), (10000, 100.)],
        }
        for scenario_name, scenario in SCENARIOS.items():
            for direction in (-1, 1):
                for path, ticks in tapes.items():
                    with self.subTest(scenario=scenario_name, side=direction, path=path):
                        spec = replace(order(direction, latency=scenario.latency_ms),
                                       slippage_price=scenario.slippage,
                                       commission_per_lot_side=scenario.fee)
                        reference = BracketReplay(spec, 10000, 1.)
                        cached = CachedBracketReplay(spec, 10000, 1.)
                        for ts, center in ticks:
                            mid = 100. + direction * (center - 100.)
                            q = scenario_quote(Quote(ts, mid - .107, mid + .123), scenario)
                            reference.step(q)
                            cached.step(q)
                            self.assertEqual(reference.snapshot(ts), cached.snapshot(ts))
                            self.assertEqual(reference.events, cached.events)
                        if path == "expired":
                            self.assertTrue(cached.expired)
                        elif path == "no_service":
                            self.assertEqual(cached.snapshot(16000)["status"], "open_unresolved")
                        else:
                            self.assertEqual(cached.reason, path)
                            self.assertIsNotNone(cached.exit)


if __name__ == "__main__":
    unittest.main()
