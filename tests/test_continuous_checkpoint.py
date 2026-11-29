import csv
import gzip
import hashlib
import tempfile
import unittest
from concurrent.futures.process import BrokenProcessPool
from contextlib import ExitStack
from pathlib import Path
from goldedge.benchmark_breakout import fixture
from goldedge.checkpoint_breakout import items
from goldedge.continuous_checkpoint import continuous,pack
from goldedge.hyp004_core import ARMS,SCENARIOS
from goldedge.hyp004_runner import BreakoutRun,replay_day
from goldedge.discovery_replay import bounds


def reference(data,root):
    runs={k:BreakoutRun(v) for k,v in SCENARIOS.items()}
    with ExitStack() as stack:
        for k,r in runs.items():
            f=stack.enter_context(gzip.open(root/(k+".gz"),"wt",encoding="utf-8",newline=""))
            r.mark_writer=csv.writer(f)
            r.mark_writer.writerow(["quote_ms","decision_ms",*ARMS])
        for d,qs,row in data:
            replay_day(d,qs,row,runs)
        for r in runs.values():
            r.terminal(bounds(data[-1][0])[1]-1)
    return {"state":pack(runs),"marks":{k:hashlib.sha256(gzip.decompress((root/(k+".gz")).read_bytes())).hexdigest() for k in runs}}


class ContinuousCheckpointTests(unittest.TestCase):
    def compare(self,data,crash=False):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            ref=reference(data,root)
            target=root/"segments"
            if crash:
                with self.assertRaises(BrokenProcessPool):
                    continuous(list(items(data)),target,1,1)
                self.assertTrue((target/"000000.json").exists())
                before=(target/"000000.json").read_bytes()
            got=continuous(list(items(data)),target,1)
            self.assertEqual(got["state"],ref["state"])
            self.assertEqual(got["marks"],ref["marks"])
            if crash:
                self.assertEqual(got["reused"],1)
                self.assertEqual((target/"000000.json").read_bytes(),before)

    def test_flat_and_shared(self):
        self.compare(fixture(3,20,"diverse"))

    def test_carry_crash_resume(self):
        data=fixture(3,20,"repeated")
        d,qs,row=data[0]
        data[0]=(d,qs[:-2],row)
        self.compare(data,True)

    def test_unresolved_terminal(self):
        data=fixture(1,20,"diverse")
        d,qs,row=data[0]
        data[0]=(d,qs[:-2],row)
        self.compare(data)

    def test_segment_tamper(self):
        data=list(items(fixture(1,20,"diverse")))
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            continuous(data,root,1)
            p=root/"000000-base.csv.gz"
            p.write_bytes(p.read_bytes()+b"x")
            with self.assertRaises(ValueError):
                continuous(data,root,1)
