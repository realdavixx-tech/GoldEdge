import unittest
from datetime import date,timedelta
from goldedge.execution import Quote
from goldedge.hyp002_core import HOLD
from goldedge.hyp_cov002 import decision_times
from goldedge.hyp002_runner import ScenarioRun
from goldedge.benchmark_replay import fixture,replay_fixture
from goldedge.batch_replay import batch_replay


class BatchReplayTests(unittest.TestCase):
    def test_parallel_reduction_exact(self):
        data=fixture(8,30,"diverse")
        expected=replay_fixture(data,ScenarioRun)
        for workers in (1,2,4):
            result,fallback=batch_replay(data,workers)
            self.assertFalse(fallback)
            self.assertEqual(result,expected)

    def test_repeated_quotes_exact(self):
        data=fixture(3,40,"repeated")
        result,fallback=batch_replay(data)
        self.assertFalse(fallback)
        self.assertEqual(result,replay_fixture(data,ScenarioRun))

    def test_carry_fallback(self):
        d=date(2019,1,7)
        t=int(next(decision_times(d)).timestamp())*1000
        data=[(d,[Quote(t-HOLD-1,1900.,1900.2),
                  Quote(t-1,1902.,1902.2),Quote(t+500,1902.,1902.2)]),
              (d+timedelta(days=1),[Quote(t+86400000,1903.,1903.2)])]
        result,fallback=batch_replay(data,2)
        self.assertTrue(fallback)
        self.assertEqual(result,replay_fixture(data,ScenarioRun))

    def test_empty_days_retained(self):
        d=date(2019,1,7)
        data=[(d,[]),(d+timedelta(days=1),[])]
        result,fallback=batch_replay(data,2)
        self.assertFalse(fallback)
        self.assertEqual(result,replay_fixture(data,ScenarioRun))

    def test_bad_calendar_and_quote_order(self):
        d=date(2019,1,7)
        with self.assertRaises(ValueError):
            batch_replay([(d,[]),(d+timedelta(days=2),[])])
        t=int(next(decision_times(d)).timestamp())*1000
        q=Quote(t,1900.,1900.2)
        with self.assertRaises(ValueError):
            batch_replay([(d,[q,q])])

    def test_unresolved_terminal_fallback(self):
        d=date(2019,1,7)
        t=int(next(decision_times(d)).timestamp())*1000
        data=[(d,[Quote(t-HOLD-1,1900.,1900.2),
                  Quote(t-1,1902.,1902.2),Quote(t+500,1902.,1902.2)])]
        result,fallback=batch_replay(data)
        self.assertTrue(fallback)
        self.assertEqual(result,replay_fixture(data,ScenarioRun))
