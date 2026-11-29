import json
import tempfile
import unittest
from pathlib import Path
from goldedge.account_replay import AccountReplay, EntryGuard
from goldedge.execution import Order, Quote
from goldedge.replay_records import ReplayRecorder


def read(folder,name):
    return [json.loads(line) for line in (folder/(name+".jsonl")).read_text().splitlines()]


def scenario(a):
    t=86399000
    a.submit(Order(t,1,1.,100.,3000,0,0,1000,0.,0.))
    a.quote(Quote(t+1,100.,100.2))
    a.quote(Quote(t+500,98.,98.2))
    a.advance(86400000)
    assert a.snapshot()["active"]["status"]=="open_unresolved"
    a.quote(Quote(t+5000,101.,101.2))
    a.submit(Order(t+6000,-1,1.,100.,1000,0,0,1000,0.,0.))
    a.advance(t+8000)
    return a.snapshot()


class RecorderTests(unittest.TestCase):
    def test_equivalence_and_cross_day(self):
        baseline=AccountReplay(1000.,EntryGuard(2.,700.))
        expected=scenario(baseline)
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/"run"
            with ReplayRecorder(folder) as r:
                streamed=AccountReplay(1000.,EntryGuard(2.,700.),recorder=r)
                self.assertEqual(scenario(streamed),expected)
                self.assertEqual((streamed.events,streamed.trades,streamed.equity_curve),([],[],[]))
            self.assertEqual(read(folder,"events"),json.loads(json.dumps(baseline.events)))
            self.assertEqual(read(folder,"trades"),json.loads(json.dumps(baseline.trades)))
            buckets=read(folder,"equity_buckets")
            self.assertEqual(len(buckets),2)
            self.assertEqual(sum(b["marks"] for b in buckets),len(baseline.equity_curve))
            self.assertEqual(min(b["low"] for b in buckets),expected["trough"])
            self.assertEqual(max(b["max_drawdown"] for b in buckets),expected["max_observed_drawdown"])
            self.assertEqual(r.counts["equity_buckets"],2)

    def test_large_flat_stream_no_list_growth(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/"run"
            with ReplayRecorder(folder) as r:
                a=AccountReplay(1000.,EntryGuard(1.,100.),recorder=r)
                for t in range(1,100001):
                    a.quote(Quote(t,100.,100.2))
                self.assertEqual(a.equity_curve,[])
                self.assertEqual(a.snapshot()["balance"],1000.)
            self.assertEqual(r.counts["equity_marks"],100000)
            self.assertEqual(len(read(folder,"equity_buckets")),2)

    def test_missing_interval_not_filled(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/"run"
            with ReplayRecorder(folder) as r:
                a=AccountReplay(1000.,EntryGuard(1.,100.),recorder=r)
                a.quote(Quote(1,100.,100.2))
                a.quote(Quote(180001,100.,100.2))
            self.assertEqual([b["bucket_ms"] for b in read(folder,"equity_buckets")],[0,180000])

    def test_guard_still_sees_intraminute_loss(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/"run"
            with ReplayRecorder(folder) as r:
                a=AccountReplay(1000.,EntryGuard(1.,900.),recorder=r)
                a.submit(Order(0,1,1.,100.,1000,0,0,500,0.,0.))
                a.quote(Quote(1,100.,100.2))
                a.quote(Quote(100,98.,98.2))
                a.quote(Quote(1002,101.,101.2))
                self.assertTrue(a.snapshot()["guard_latched"])
            self.assertTrue(any(e["kind"]=="equity_guard_latched" for e in read(folder,"events")))

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/"run"
            with ReplayRecorder(folder):
                pass
            with self.assertRaises(FileExistsError):
                with ReplayRecorder(folder):
                    pass
