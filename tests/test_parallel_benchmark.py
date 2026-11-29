import unittest
from goldedge.parallel_benchmark import parallel_replay,parallel_bootstrap,dispatch,bootstrap_job
from goldedge.benchmark_replay import fixture,replay_fixture
from goldedge.hyp002_runner import ScenarioRun
from goldedge.hyp002_stats import LENGTHS,paired_bootstrap

class ParallelBenchmarkTests(unittest.TestCase):
    def test_spawned_scenarios_match_reference(self):
        expected=replay_fixture(fixture(2,20,"diverse"),ScenarioRun)
        for workers in (1,2):
            self.assertEqual(parallel_replay(2,20,"diverse",workers),expected)

    def test_spawned_bootstrap_matches_reference(self):
        values={"reversal":[float(i%7) for i in range(41)],
                "continuation":[float(i%11-5) for i in range(41)]}
        expected={str(n):paired_bootstrap(values,n,replicates=29) for n in LENGTHS}
        for workers in (1,2,4):
            self.assertEqual(parallel_bootstrap(values,29,workers),expected)

    def test_worker_bound(self):
        for n in (0,17):
            with self.assertRaises(ValueError):
                dispatch(bootstrap_job,[],n)
