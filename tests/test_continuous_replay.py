import json
import tempfile
import unittest
from datetime import date,timedelta
from pathlib import Path
from goldedge.account_replay import AccountReplay,EntryGuard
from goldedge.continuous_replay import calendar,day_stream,flat_continuous
from goldedge.discovery_replay import bounds
from goldedge.execution import Order,Quote
from goldedge.replay_records import ReplayRecorder
from goldedge.signal_clock import ClockSpec,SignalClock

DAY=date(2019,1,7)
NEXT=DAY+timedelta(days=1)
END=NEXT+timedelta(days=1)


class Archive:
    def __init__(self,rows):
        self.rows=rows
    def day(self,d):
        return self.rows[d]


def read(folder,name):
    return [json.loads(line) for line in (folder/(name+".jsonl")).read_text().splitlines()]


def scheduler(recorder=None):
    a=AccountReplay(1000.,EntryGuard(1.,100.),recorder=recorder)
    return SignalClock(a,ClockSpec(86399000,86403000,1000,500,1),
                       Order(0,1,1.,100.,2000,0,0,100,0.,0.),
                       lambda h:1,recorder=recorder)


class ContinuousTests(unittest.TestCase):
    def test_cross_day_and_stream_equivalence(self):
        qs=[Quote(86398999,100.,100.2),Quote(86399001,100.,100.2),
            Quote(86401500,101.,101.2)]
        baseline=scheduler()
        expected=baseline.run(qs)
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/"run"
            with ReplayRecorder(folder) as recorder:
                streamed=scheduler(recorder)
                actual=streamed.run(iter(qs))
                self.assertEqual(actual["account"],expected["account"])
                self.assertEqual(actual["decision_counts"],expected["decision_counts"])
                self.assertEqual(actual["decisions"],[])
            self.assertEqual(read(folder,"decisions"),expected["decisions"])
            trade=read(folder,"trades")[0]
            self.assertEqual(trade["entry"][0],86399001)
            self.assertEqual(trade["exit"][0],86401500)

    def test_prefix_with_future_quotes(self):
        qs=[Quote(86398999,100.,100.2),Quote(86399001,100.,100.2),
            Quote(86401500,101.,101.2)]
        a=scheduler().run(qs[:2],as_of_ms=86400000)
        b=scheduler().run(qs,as_of_ms=86400000)
        self.assertEqual(a,b)
        self.assertEqual(a["account"]["active"]["status"],"open_unresolved")

    def test_missing_day_and_terminal_inventory(self):
        start,_=bounds(DAY)
        archive=Archive({DAY:("saved",2,[Quote(start+299000,100.,100.2),
                                         Quote(start+599000,100.,100.2)]),
                         NEXT:("reviewed_empty",0,[])})
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/"run"
            r=flat_continuous(archive,DAY,END,folder)
            self.assertEqual(r["ticks"],2)
            self.assertEqual(r["decisions"],576)
            self.assertEqual(r["orders_submitted"],0)
            self.assertEqual(r["days"][1]["ticks"],0)
            self.assertEqual(len(read(folder,"decisions")),576)
            self.assertEqual(len(r["files"]),4)

    def test_day_boundary_and_count_fail_closed(self):
        start,end=bounds(DAY)
        for expected,quotes in [(1,[Quote(end,100.,100.2)]),
                                (2,[Quote(start,100.,100.2)]),
                                (2,[Quote(start,100.,100.2),Quote(start,100.,100.2)])]:
            with self.assertRaises(ValueError):
                list(day_stream(Archive({DAY:("saved",expected,quotes)}),[DAY],[]))

    def test_reserved_calendar_rejected(self):
        with self.assertRaises(ValueError):
            calendar(date(2021,12,31),date(2022,1,2))
        self.assertEqual(calendar(date(2021,12,31),date(2022,1,1)),(date(2021,12,31),))

    def test_reproducible_record_hashes(self):
        start,_=bounds(DAY)
        archive=Archive({DAY:("saved",1,[Quote(start+299000,100.,100.2)])})
        with tempfile.TemporaryDirectory() as tmp:
            a=flat_continuous(archive,DAY,NEXT,Path(tmp)/"a")
            b=flat_continuous(archive,DAY,NEXT,Path(tmp)/"b")
            self.assertEqual(a,b)
