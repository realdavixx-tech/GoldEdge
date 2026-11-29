import json
import tempfile
import unittest
from concurrent.futures.process import BrokenProcessPool
from pathlib import Path
from goldedge.benchmark_breakout import fixture,replay
from goldedge.checkpoint_breakout import checkpoint_replay
from goldedge.hyp004_runner import BreakoutRun
from goldedge.recovery_checkpoint import encode


class CheckpointBatchTests(unittest.TestCase):
    def test_exact_and_resume(self):
        data=fixture(3,40,"diverse")
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            ref=json.loads(encode(replay(data,BreakoutRun,root/"ref")))
            target=root/"jobs"
            self.assertEqual(checkpoint_replay(data,target,2),ref)
            files=list((target/"batches").glob("*.json"))
            self.assertEqual(len(files),3)
            before={p.name:p.stat().st_mtime_ns for p in files}
            self.assertEqual(checkpoint_replay(data,target,1),ref)
            self.assertEqual(before,{p.name:p.stat().st_mtime_ns for p in files})

    def test_worker_death_and_resume(self):
        data=fixture(5,30,"repeated")
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            ref=json.loads(encode(replay(data,BreakoutRun,root/"ref")))
            target=root/"jobs"
            with self.assertRaises(BrokenProcessPool):
                checkpoint_replay(data,target,1,crash_index=2)
            files=list((target/"batches").glob("*.json"))
            self.assertGreaterEqual(len(files),2)
            before={p.name:p.read_bytes() for p in files}
            self.assertEqual(checkpoint_replay(data,target,2),ref)
            for name,blob in before.items():
                self.assertEqual((target/"batches"/name).read_bytes(),blob)

    def test_tampering(self):
        data=fixture(1,10,"repeated")
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)
            checkpoint_replay(data,target,1)
            p=target/"batches"/"000000.json"
            x=json.loads(p.read_bytes())
            x["payload"]["index"]=99
            p.write_text(json.dumps(x))
            with self.assertRaises(ValueError):
                checkpoint_replay(data,target,1)

    def test_unsafe_carry_blocks(self):
        data=fixture(2,20,"diverse")
        d,qs,row=data[0]
        data[0]=(d,qs[:-2],row)
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                checkpoint_replay(data,Path(tmp),1)
