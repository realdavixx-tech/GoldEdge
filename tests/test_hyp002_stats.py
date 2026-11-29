import math
import random
import unittest
from goldedge.hyp002_stats import paired_bootstrap,holm,removal_checks,SEED,HURDLE

class HypStatsTests(unittest.TestCase):
    def test_constant_and_null(self):
        r=paired_bootstrap({"reversal":[5.]*12,"continuation":[2.5]*12},5,replicates=99)
        self.assertEqual(r["reversal"]["p_one_sided"],.01)
        self.assertEqual(r["reversal"]["lower_simultaneous_97_5_usd"],5.)
        self.assertEqual(r["continuation"]["p_one_sided"],1.)
        self.assertEqual(r["continuation"]["lower_simultaneous_97_5_usd"],2.5)

    def test_explicit_circular_indices(self):
        series={"reversal":[1.,4.,7.,-2.,8.,6.,3.],
                "continuation":[6.,-4.,2.,0.,8.,-3.,4.]}
        n=7
        length=3
        b=99
        rng=random.Random(SEED)
        means={k:math.fsum(v)/n for k,v in series.items()}
        draws={k:[] for k in series}
        for _ in range(b):
            idx=[]
            for block in range(math.ceil(n/length)):
                start=rng.randrange(n)
                idx.extend((start+j)%n for j in range(length))
            idx=idx[:n]
            for k,v in series.items():
                draws[k].append(math.fsum(v[i]-means[k] for i in idx)/n)
        r=paired_bootstrap(series,length,replicates=b)
        for k in series:
            self.assertEqual(r[k]["p_one_sided"],(1+sum(x>=means[k]-HURDLE for x in draws[k]))/(b+1))
            self.assertAlmostEqual(r[k]["lower_simultaneous_97_5_usd"],means[k]-sorted(draws[k])[math.ceil(.975*b)-1])
        self.assertEqual(r,paired_bootstrap(series,length,replicates=b))

    def test_holm_stepdown(self):
        r=holm({"reversal":.02,"continuation":.04})
        self.assertTrue(r["reversal"]["reject"])
        self.assertTrue(r["continuation"]["reject"])
        self.assertEqual(r["continuation"]["p_adjusted"],.04)
        r=holm({"reversal":.03,"continuation":.04})
        self.assertFalse(r["reversal"]["reject"])
        self.assertFalse(r["continuation"]["reject"])

    def test_remove_largest_contribution(self):
        r=removal_checks(["2015-01-01","2015-01-02","2016-01-01"],[5.,4.,-1.])
        self.assertEqual(r["best_paired_day"],"2015-01-01")
        self.assertEqual(r["best_paired_year"],"2015")
        self.assertEqual(r["mean_without_best_day"],1.5)
        self.assertEqual(r["mean_without_best_year"],-1.)

    def test_invalid_pairs(self):
        for v in ([],[float("nan")]*5,[1.]*4):
            with self.assertRaises(ValueError):
                paired_bootstrap({"reversal":[1.]*5,"continuation":v},5,replicates=3)
