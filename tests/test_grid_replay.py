import unittest
import random
import math
from goldedge.grid_replay import units,grid_price,grid_widen,GridScenarioRun
from goldedge.fast_replay import rounded_price,widened_prices
from goldedge.benchmark_replay import fixture,replay_fixture
from goldedge.hyp002_runner import ScenarioRun
from goldedge.benchmark_grid import run


class GridReplayTests(unittest.TestCase):
    def test_exact_rounding_boundaries(self):
        rng=random.Random(4317)
        values=[n/2000 for n in range(3799900,3800101)]
        values += [rng.randrange(1,2000000001)/2000 for _ in range(5000)]
        for raw in values:
            self.assertIsNotNone(units(raw))
            for side in (-1,1):
                for slip in (.05,.10):
                    self.assertEqual(grid_price(raw,side,slip,.01),
                                     rounded_price(raw,side,slip,.01))

    def test_off_grid_fallback(self):
        for raw in (math.nextafter(1900.,math.inf),math.nextafter(1900.,0.),
                    1900.00001,1000001.):
            self.assertIsNone(units(raw))
            for side in (-1,1):
                self.assertEqual(grid_price(raw,side,.05,.01),
                                 rounded_price(raw,side,.05,.01))
        self.assertEqual(grid_price(1900.123,1,.07,.03),
                         rounded_price(1900.123,1,.07,.03))

    def test_stress_widening(self):
        rng=random.Random(4317)
        for i in range(3000):
            b=rng.randrange(1,2000000000)
            a=b+rng.randrange(0,2000)
            bid,ask=b/2000,a/2000
            self.assertEqual(grid_widen(bid,ask,2),widened_prices(bid,ask,2))
        self.assertEqual(grid_widen(1900.00001,1900.12345,2),
                         widened_prices(1900.00001,1900.12345,2))

    def test_full_paths(self):
        for pattern in ("repeated","diverse"):
            data=fixture(3,100,pattern)
            self.assertEqual(replay_fixture(data,GridScenarioRun),
                             replay_fixture(data,ScenarioRun))

    def test_gzip_benchmark(self):
        self.assertEqual(run(1,20,"diverse",1)["status"],"synthetic_exact_match")
