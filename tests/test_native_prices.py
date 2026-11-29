import math
import random
import unittest
from goldedge.native_prices import prepare_prices, reference_prices
from goldedge.benchmark_native_prices import run


class NativePriceTests(unittest.TestCase):
    def test_grid_and_boundaries(self):
        rng=random.Random(4317)
        b=[n/2000 for n in range(3799900,3800101)]
        b += [rng.randrange(10000,1999990000)/2000 for _ in range(5000)]
        a=[(round(x*2000)+rng.randrange(0,2000))/2000 for x in b]
        for stress in (False,True):
            rows,n=prepare_prices(b,a,stress)
            self.assertEqual(rows,reference_prices(b,a,stress))
            self.assertGreater(n,0)

    def test_fallback(self):
        b=[math.nextafter(1900.,math.inf),1900.00001,1000001.,1900.,999999.99]
        a=[1900.12345,1900.12345,1000001.10,1900.0005,1000000.]
        for stress in (False,True):
            rows,n=prepare_prices(b,a,stress)
            self.assertEqual(rows,reference_prices(b,a,stress))
            self.assertLess(n,len(b))

    def test_invalid(self):
        for b,a in (([1.],[.9]),([0.],[1.]),([float("nan")],[1.]),
                    ([1.],[float("inf")]),([1.],[])):
            with self.assertRaises(ValueError):
                prepare_prices(b,a)
        with self.assertRaises(ValueError):
            prepare_prices([1.],[4.],True)

    def test_empty(self):
        self.assertEqual(prepare_prices([],[]),( [],0))

    def test_benchmark(self):
        self.assertEqual(run(2,20,"diverse",1)["status"],"synthetic_price_exact_match")
