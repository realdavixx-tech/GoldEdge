import tempfile
import unittest
from pathlib import Path
from goldedge.benchmark_breakout import benchmark,fixture,replay
from goldedge.fast_breakout import FastMatchedBreakout,FastBreakoutRun
from goldedge.hyp004_runner import BreakoutRun
from goldedge.hyp004_core import SCENARIOS
from goldedge.execution import Quote


class FastBreakoutTests(unittest.TestCase):
    def test_patterns(self):
        for p in ("diverse","repeated"):
            self.assertEqual(benchmark(3,100,p,1)["status"],"synthetic_exact_match")

    def test_shared_orders_independent_accounts(self):
        _,_,row=fixture(1,10,"repeated")[0]
        m=FastMatchedBreakout(row,SCENARIOS["base"])
        self.assertIs(m.replays["breakout"],m.replays["long"])
        r=FastBreakoutRun(SCENARIOS["base"])
        self.assertIsNot(r.paths["breakout"],r.paths["long"])

    def test_carry_and_unresolved(self):
        data=fixture(3,20,"diverse")
        d,qs,row=data[0]
        data[0]=(d,qs[:-2],row)
        d,qs,row=data[-1]
        data[-1]=(d,qs[:-2],row)
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            self.assertEqual(replay(data,BreakoutRun,root/"ref"),
                             replay(data,FastBreakoutRun,root/"fast"))

    def test_expiry(self):
        data=fixture(1,20,"diverse")
        d,qs,row=data[0]
        t=row["decision_ms"]
        data[0]=(d,[q for q in qs if q.ts<=t or q.ts>t+30500],row)
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            self.assertEqual(replay(data,BreakoutRun,root/"ref"),
                             replay(data,FastBreakoutRun,root/"fast"))
