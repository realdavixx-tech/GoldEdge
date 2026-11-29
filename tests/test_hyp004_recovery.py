import csv
import gzip
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from goldedge import hyp004_recovery as r
from goldedge import hyp004_runner as h
from goldedge.benchmark_breakout import fixture
from goldedge.continuous_checkpoint import pack,restore
from goldedge.recovery_checkpoint import atomic_json,digest,save_checkpoint
from goldedge.execution import check


class RecoveryTests(unittest.TestCase):
    def test_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            plan={"id":h.ID}
            folder=root/r.ATTEMPT
            folder.mkdir()
            files={}
            for name in r.FILES:
                p=folder/name
                p.write_bytes(b"partial")
                files[name]={"bytes":7,"sha256":digest(p)}
            metadata={"manifest_sha256":h.MANIFEST_SHA,"coverage_report_sha256":h.REPORT_SHA,"coverage_days_sha256":h.DAYS_SHA}
            incident=root/(r.ATTEMPT+".incident.json")
            atomic_json(incident,{"attempt":r.ATTEMPT,"classification":"operator_reported_native_crash",
                "strategy_conclusion":None,"original_metadata":metadata,"files":files})
            report=root/"report.json"
            report.write_bytes(b"qualification")
            rows=[{"plan":h.ID,"attempt":r.ATTEMPT,"status":"error","spec":plan,
                "metadata":metadata,"evidence":{"incident_sha256":digest(incident)}},
                {"plan":r.QUAL_ID,"attempt":r.QUAL_ATTEMPT,"status":"completed","evidence":{"report_sha256":digest(report)}}]
            with patch.object(r,"QUAL_SHA",digest(report)):
                self.assertEqual(r.authorize(rows,plan,root,root)[2],[])
                (folder/r.FILES[0]).write_bytes(b"changed")
                with self.assertRaises(ValueError):
                    r.authorize(rows,plan,root,root)

    def test_chain_and_assembly(self):
        data=fixture(3,30,"diverse")
        days=tuple(d for d,_,_ in data)
        by_day={d:(qs,row) for d,qs,row in data}
        executed=[]
        def execute(root,i,key,state,chunk):
            executed.append(i)
            runs=restore(state)
            from contextlib import ExitStack
            artifacts=r.artifact_paths(root,i)
            ticks=0
            dates=[]
            counts={}
            with ExitStack() as stack:
                f=stack.enter_context(artifacts["decisions"].open("w",encoding="utf-8"))
                for k,run in runs.items():
                    stream=stack.enter_context(gzip.open(artifacts[k],"wt",encoding="utf-8",newline=""))
                    run.mark_writer=csv.writer(stream)
                for d in chunk:
                    qs,row=by_day[d]
                    ticks+=len(qs)
                    dates.append(str(d))
                    counts[row["reason"]]=counts.get(row["reason"],0)+1
                    f.write(json.dumps(row)+"\n")
                    h.replay_day(d,qs,row,runs)
            save_checkpoint(root/f"{i:06d}.json",key,i,{"runs":pack(runs),"ticks":ticks,"dates":dates,"counts":counts},artifacts)
        with tempfile.TemporaryDirectory() as tmp, patch.object(r,"CHUNK",1):
            root=Path(tmp)
            segments=root/"segments"
            ref={k:h.BreakoutRun(v) for k,v in h.SCENARIOS.items()}
            for d,qs,row in data:
                h.replay_day(d,qs,row,ref)
            for run in ref.values():
                run.terminal(r.bounds(days[-1])[1]-1)
            got=r.chain(segments,{"test":True},days,execute)
            self.assertEqual(pack(got[0]),pack(ref))
            self.assertEqual(executed,[0,1,2])
            executed.clear()
            again=r.chain(segments,{"test":True},days,execute)
            self.assertEqual(pack(again[0]),pack(ref))
            self.assertEqual(executed,[])
            r.assemble(segments,root,days)
            self.assertEqual(len((root/"decisions.jsonl").read_text().splitlines()),3)
            with gzip.open(root/"base_active_marks.csv.gz","rt") as f:
                self.assertEqual(next(f).strip(),"quote_ms,decision_ms,breakout,long,placebo")
            (segments/"000001.json").unlink()
            with self.assertRaises(ValueError):
                r.chain(segments,{"test":True},days,execute)
            self.assertEqual(executed,[])

    def test_controller_lock(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"lock"
            with r.controller_lock(p):
                with self.assertRaises(OSError):
                    with r.controller_lock(p):
                        pass
            with r.controller_lock(p):
                pass
