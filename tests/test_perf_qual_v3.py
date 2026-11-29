import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from goldedge import perf_qual_v3 as qual
from goldedge.benchmark_breakout import fixture


class FakeArchive:
    def __init__(self,data):
        self.data={d:qs for d,qs,_ in data}
    def day(self,d):
        qs=self.data[d]
        return ("saved" if qs else "reviewed_empty"),len(qs),iter(qs)


class HistoricalAdapterTests(unittest.TestCase):
    def test_fixed_schedule(self):
        self.assertEqual(len(qual.DAYS),28)
        rows=[qual.scheduled(d) for d in qual.DAYS if d.weekday()<5]
        self.assertEqual(len(rows),20)
        self.assertTrue(all(r["engineering_only"] and
                            r["noon_ms"]-r["decision_ms"]==7200000
                            for r in rows))

    def test_adapter_exact(self):
        data=fixture(3,30,"diverse")
        archive=FakeArchive(data)
        with tempfile.TemporaryDirectory() as tmp, patch.object(qual,"DAYS",tuple(d for d,_,_ in data)):
            root=Path(tmp)
            ref=qual.qualify_engine(archive,root/"ref",False,{})
            fast=qual.qualify_engine(archive,root/"fast",True,{},2)
            warm=qual.qualify_engine(archive,root/"fast",True,{},2)
            self.assertEqual(ref["hashes"],fast["hashes"])
            self.assertEqual(fast["hashes"],warm["hashes"])
            self.assertEqual(ref["counts"],fast["counts"])

    def test_denominator_rejects(self):
        with self.assertRaises(ValueError):
            qual.compare({"ticks":0,"days":28},{})
