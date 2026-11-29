import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from concurrent.futures.process import BrokenProcessPool
from goldedge import perf_qual_continuous as q
from goldedge.benchmark_breakout import fixture


class Archive:
    def __init__(self,data):
        self.data={d:qs for d,qs,_ in data}
        self.loaded=[]
    def day(self,d):
        self.loaded.append(d)
        qs=self.data[d]
        return ("saved" if qs else "reviewed_empty"),len(qs),iter(qs)


class ContinuousHistoricalTests(unittest.TestCase):
    def test_interrupted_adapter(self):
        data=fixture(3,30,"diverse")
        archive=Archive(data)
        days=tuple(d for d,_,_ in data)
        with tempfile.TemporaryDirectory() as tmp, patch.object(q,"DAYS",days), patch.object(q,"CHUNK",1):
            root=Path(tmp)
            ref=q.reference(archive,root/"ref")
            with self.assertRaises(BrokenProcessPool):
                q.run_chain(archive,root/"segments",{"test":True},1)
            archive.loaded.clear()
            got=q.run_chain(archive,root/"segments",{"test":True})
            self.assertEqual(archive.loaded,list(days[1:]))
            self.assertEqual(got["reused"],1)
            for k in ("state","marks","coverage","ticks","counts"):
                self.assertEqual(ref[k],got[k])

    def test_denominator(self):
        with self.assertRaises(ValueError):
            q.compare({"ticks":0},{})

    def test_fixed_protocol(self):
        self.assertEqual(len(q.DAYS),28)
        self.assertEqual(q.CHUNK,7)
