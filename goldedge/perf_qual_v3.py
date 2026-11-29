"""Fixed discovery engineering workload, no HYP-004 signals or inference."""
import argparse
import csv
import gzip
import json
import time
from contextlib import ExitStack
from datetime import date
from pathlib import Path
from . import ledger
from .data_qa import SOURCE,SOURCE_ID,require
from .continuous_full import digest
from .discovery_replay import DiscoveryArchive,bounds
from .hyp002_runner import MANIFEST_SHA
from .hyp004_runner import BreakoutRun,replay_day
from .hyp004_core import ARMS,SCENARIOS
from .checkpoint_breakout import job,reduce_day
from .checkpoint_batches import ordered_batches
from .fast_replay import LocalDayCache
from .perf_qual import DAYS,canonical_hash,content_hash
from .qa_sessions import local_to_utc
from .recovery_checkpoint import atomic_json

ID="PERF-QUAL-002"
PLAN=ledger.ROOT/"experiments"/"perf-qual-002.json"


def scheduled(day):
    if day.weekday()>=5:
        return None
    t=int(local_to_utc(day,10).timestamp())*1000
    noon=int(local_to_utc(day,12).timestamp())*1000
    cutoff=int(local_to_utc(day,11).timestamp())*1000
    return {"decision_ms":t,"noon_ms":noon,"cutoff_ms":cutoff,
            "reason":"signal","directions":{"breakout":1 if day.toordinal()%2==0 else -1,
            "long":1,"placebo":-1},"engineering_only":True}


def load_items(archive,coverage,timing):
    for d in DAYS:
        start=time.perf_counter()
        status,n,stream=archive.day(d)
        qs=[[q.ts,q.bid,q.ask] for q in stream]
        require(len(qs)==n,"Tick count mismatch")
        coverage.append({"date":str(d),"status":status,"ticks":n})
        timing["load_seconds"]+=time.perf_counter()-start
        yield {"date":str(d),"quotes":qs,"row":scheduled(d)}


def qualify_engine(archive,root,parallel,identity,workers=8):
    root=Path(root)
    root.mkdir(parents=True,exist_ok=True)
    coverage=[]
    timing={"load_seconds":0.,"reduce_seconds":0.}
    runs={k:BreakoutRun(v) for k,v in SCENARIOS.items()}
    cache=LocalDayCache()
    start=time.perf_counter()
    with ExitStack() as stack:
        writers={}
        for k,r in runs.items():
            f=stack.enter_context(gzip.open(root/(k+".gz"),"wt",encoding="utf-8",newline="",compresslevel=1))
            writers[k]=csv.writer(f)
            writers[k].writerow(["quote_ms","decision_ms",*ARMS])
            r.mark_writer=writers[k]
        if parallel:
            batches=ordered_batches(job,load_items(archive,coverage,timing),root/"batches",identity,workers)
            try:
                for i,result in batches:
                    before=time.perf_counter()
                    for k,r in runs.items():
                        reduce_day(r,DAYS[i],result[k],writers[k],cache)
                    timing["reduce_seconds"]+=time.perf_counter()-before
            finally:
                batches.close()
        else:
            from .execution import Quote
            for item in load_items(archive,coverage,timing):
                before=time.perf_counter()
                replay_day(date.fromisoformat(item["date"]),[Quote(*q) for q in item["quotes"]],item["row"],runs)
                timing["reduce_seconds"]+=time.perf_counter()-before
        end=bounds(DAYS[-1])[1]-1
        for r in runs.values():
            r.terminal(end)
    state={"coverage":coverage,"runs":{k:{"records":r.records,"issues":r.issues,
        "counts":dict(r.counts),"paths":{a:vars(p) for a,p in r.paths.items()},
        "active":None if r.active is None else r.active.snapshot(end)} for k,r in runs.items()}}
    counts={k:dict(r.counts) for k,r in runs.items()}
    hashes={"state":canonical_hash(state),**{k:content_hash(root/(k+".gz")) for k in runs}}
    return {"ticks":sum(x["ticks"] for x in coverage),"days":len(coverage),"counts":counts,
            "hashes":hashes,"seconds":time.perf_counter()-start,**timing}


def compare(ref,other):
    for r in (ref,other):
        require(r["ticks"]==1801550 and r["days"]==28,"Engineering denominator mismatch")
        require(all(v.get("signal")==20 and v.get("closed",0)>0 for v in r["counts"].values()),"Nonvacuous order count required")
    require(ref["counts"]==other["counts"] and ref["hashes"]==other["hashes"],"Exact historical mismatch")


def run():
    plan=json.loads(PLAN.read_text(encoding="utf-8"))
    records=list(ledger.history())
    require(any(r["plan"]==ID and r["spec"]==plan for r in records),"Register exact engineering plan")
    require(not any(r["plan"]==ID and r["attempt"] for r in records),"Existing qualification attempt")
    require(digest(SOURCE/"manifest.json")==MANIFEST_SHA,"Manifest mismatch")
    archive=DiscoveryArchive()
    identity={"purpose":ID,"source":SOURCE_ID,"manifest":MANIFEST_SHA,"plan":digest(PLAN),"code":ledger.code_hash()}
    attempt=ledger.start(ID,identity)
    root=ledger.ROOT/"local"/ID.lower()/"results"/attempt
    root.mkdir(parents=True)
    results={}
    try:
        for name,parallel in (("reference",False),("checkpoint",True),("resume",True)):
            print(ID+" "+name,flush=True)
            results[name]=qualify_engine(archive,root/("checkpoint" if parallel else "reference"),parallel,identity)
            if parallel:
                compare(results["reference"],results[name])
        require(ledger.code_hash()==identity["code"] and digest(PLAN)==identity["plan"] and
                digest(SOURCE/"manifest.json")==MANIFEST_SHA,"Provenance changed")
        report={"status":"engineering_exact_match","attempt":attempt,"identity":identity,"engines":results,
                "limits":"Fixed time-only engineering orders; no profitability inference. Single timing per stage; overlapping load and worker work; no historical carry support."}
        atomic_json(root/"report.json",report)
        ledger.finish(attempt,"completed",{"report_sha256":digest(root/"report.json")})
    except BaseException as e:
        atomic_json(root/"report.json",{"status":"error","attempt":attempt,"detail":str(e),"engines":results})
        ledger.finish(attempt,"error",{"report_sha256":digest(root/"report.json")})
        raise
    print(json.dumps({**report,"report_sha256":digest(root/"report.json")},indent=2))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--register",action="store_true")
    p.add_argument("--confirm-authorized",action="store_true")
    p.add_argument("--confirm-frozen",action="store_true")
    a=p.parse_args()
    if a.register:
        ledger.register(json.loads(PLAN.read_text(encoding="utf-8")))
        print("Registered "+ID)
    elif a.confirm_authorized and a.confirm_frozen:
        run()
    else:
        p.error("Explicit authorization and frozen implementation required")


if __name__=="__main__":
    main()
