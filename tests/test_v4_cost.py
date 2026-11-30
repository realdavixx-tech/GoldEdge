import unittest
from dataclasses import replace
from decimal import Decimal as D, localcontext
from goldedge.v4_cost import Contract, Fee, Band, Scenario, scenario_fill, roundtrip


def profile(kind="notional", rate="0.000007", quantum=None, multiplier="1"):
    return Scenario("invented", Contract(D("100"),D(".01"),D(".01"),D(".01"),D("100")),
                    Fee(kind,D(rate),D("0"),None if quantum is None else D(quantum)),
                    D(multiplier),(Band(D("1"),D("0")),Band(D("100"),D(".10"))))


def fill(p, side=1, lots=".10", mid="2500.10", bid="2500.00", ask="2500.20", residual="0"):
    return scenario_fill(p,side,D(lots),D(mid),D(bid),D(ask),D(residual))


class V4CostTests(unittest.TestCase):
    def test_quantity_and_grid(self):
        p = profile()
        self.assertEqual(fill(p).quantity,D("10"))
        self.assertEqual(p.contract.size_down(D(".105")),D(".10"))
        self.assertEqual(p.contract.size_down(D(".009")),D("0"))
        self.assertEqual(p.contract.size_down(D("110")),D("100"))
        with self.assertRaises(ValueError):
            fill(p,lots=".105")

    def test_spread_once_long_and_short(self):
        p = profile(rate="0")
        for side in (1,-1):
            result = roundtrip(fill(p,side),fill(p,-side))
            self.assertEqual(result["net"],D("-2"))
            self.assertEqual(result["price_shortfall"],D("2"))

    def test_notional_commission_on_each_fill(self):
        p = profile()
        a,b = fill(p),fill(p,-1,mid="2501.10",bid="2501",ask="2501.20")
        self.assertEqual(a.raw_fee,D(".175014"))
        self.assertEqual(b.raw_fee,D(".175070"))
        self.assertEqual(roundtrip(a,b),dict(decision_mid_gross=D("10"),fill_gross=D("8"),
                         price_shortfall=D("2"),fees=D(".350084"),net=D("7.649916")))

    def test_per_deal_rounding_and_minimum(self):
        p = profile(quantum=".01")
        a,b = fill(p),fill(p,-1,mid="2501.10",bid="2501",ask="2501.20")
        self.assertEqual(roundtrip(a,b)["net"],D("7.64"))
        p = replace(p,fee=replace(p.fee,minimum=D(".255")))
        self.assertEqual(fill(p).posted_fee,D(".26"))

    def test_legacy_style_fee_not_legacy_replay(self):
        p = profile("per_lot","3.50")
        a,b = fill(p),fill(p,-1,mid="2501.10",bid="2501",ask="2501.20")
        self.assertEqual(roundtrip(a,b)["net"],D("7.30"))

    def test_signed_residual(self):
        f = fill(profile(),residual="-.03")
        self.assertEqual(f.price,D("2500.17"))
        self.assertEqual(f.residual,D("-.30"))

    def test_grid_rounds_adversely(self):
        p = profile()
        for side,expected in ((1,"2500.21"),(-1,"2500.20")):
            f = fill(p,side,bid="2500.205",ask="2500.205",mid="2500.205")
            self.assertEqual(f.price,D(expected))

    def test_attribution(self):
        p = replace(profile(),bands=(Band(D("100"),D(".05")),))
        f = fill(p,mid="2500.10",bid="2500.20",ask="2500.40",residual=".02")
        self.assertEqual(f.price,D("2500.47"))
        self.assertEqual((f.delay,f.spread,f.adjustment,f.residual,f.rounding),
                         tuple(map(D,("2","1",".50",".20","0"))))
        self.assertEqual(f.shortfall,D("3.70"))

    def test_band_boundary_and_stress(self):
        p = profile(multiplier="2")
        self.assertEqual(fill(p,lots="1").price,D("2500.30"))
        self.assertEqual(fill(p,lots="1.01").price,D("2500.40"))
        self.assertEqual(fill(p,-1,lots="1.01").price,D("2499.80"))

    def test_profile_binding_and_different_sizes(self):
        p = profile()
        q = replace(p,spread_multiplier=D("2"))
        self.assertNotEqual(p.fingerprint(),q.fingerprint())
        self.assertEqual(p.fingerprint(),profile().fingerprint())
        for b in (fill(q,-1),fill(p,-1,lots=".11"),fill(p)):
            with self.assertRaises(ValueError):
                roundtrip(fill(p),b)

    def test_invalid_config_and_input(self):
        p = profile()
        for bands in ((),(Band(D("1"),D("0")),),(Band(D("100"),D("0")),Band(D("1"),D("0")))):
            with self.assertRaises(ValueError):
                replace(p,bands=bands)
        for kwargs in (dict(bid="2501"),dict(ask="NaN"),dict(residual="-Infinity"),dict(side=True),dict(lots="0")):
            with self.assertRaises(ValueError):
                fill(p,**kwargs)
        with self.assertRaises(ValueError):
            replace(p,fee=None)
        with self.assertRaises(ValueError):
            replace(p,spread_multiplier=D("-1"))
        with self.assertRaises(ValueError):
            scenario_fill(None,1,D(".1"),D("1"),D("1"),D("1"),D("0"))

    def test_precision_independent_of_caller_for_fixture(self):
        p = profile()
        with localcontext() as ctx:
            ctx.prec = 6
            a,b = fill(p),fill(p,-1,mid="2501.10",bid="2501",ask="2501.20")
            self.assertEqual(roundtrip(a,b)["net"],D("7.649916"))


if __name__ == "__main__":
    unittest.main()
