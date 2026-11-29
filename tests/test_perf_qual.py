import tempfile
import unittest
from pathlib import Path
from goldedge.execution import Quote
from goldedge.perf_qual import DAYS, ENGINES, scheduled, replay, compare


class FakeArchive:
    def day(self,day):
        rows=scheduled(day)
        if not rows:
            return "weekend_empty_unverified",0,iter(())
        t=rows[0]["decision_ms"]
        if day==DAYS[1]:
            return "reviewed_empty",0,iter(())
        qs=[Quote(t,1900.,1900.123),Quote(t+250,1900.01,1900.135),
            Quote(t+500,1900.03,1900.155),Quote(t+900000,1899.12345,1899.24),
            Quote(t+1801000,1901.,1901.123)]
        # One missing exit is carried until the next available day.
        if day==DAYS[3]:
            qs=qs[:-1]
        return "saved",len(qs),iter(qs)


class PerfQualTests(unittest.TestCase):
    def test_calendar(self):
        rows=[r for d in DAYS for r in scheduled(d)]
        self.assertEqual(len(rows),20)
        self.assertEqual(len(DAYS),28)
        self.assertEqual({r["directions"]["reversal"] for r in rows},{-1,1})

    def test_full_equivalence(self):
        archive=FakeArchive()
        n=sum(archive.day(d)[1] for d in DAYS)
        with tempfile.TemporaryDirectory() as folder:
            results={k:replay(archive,c,Path(folder)/k) for k,c in ENGINES.items()}
            self.assertTrue(compare(results,n))
            results["grid"]["hashes"]["state"]="wrong"
            with self.assertRaises(ValueError):
                compare(results,n)

    def test_outside_calendar(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                replay(FakeArchive(),ENGINES["reference"],Path(folder)/"bad",DAYS[:-1])

    def test_vacuous_pass_blocked(self):
        row={"ticks":0,"days":28,"groups":20,"counts":{"base":{"orders":{}}},"hashes":{}}
        with self.assertRaises(ValueError):
            compare({k:row for k in ENGINES},0)
