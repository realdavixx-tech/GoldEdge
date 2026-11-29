"""Fixed historical engineering workload; no financial summary or inference."""
import argparse
import csv
import gzip
import hashlib
import json
import time
from contextlib import ExitStack
from datetime import date,timedelta

from . import ledger
from .continuous_full import digest,write_json
from .data_qa import SOURCE,SOURCE_ID,require
from .discovery_replay import DiscoveryArchive,bounds
from .hyp002_core import ARMS,SCENARIOS
from .hyp002_runner import ScenarioRun,process_day,MANIFEST_SHA
from .fast_replay import FastScenarioRun,clear_caches
from .grid_replay import GridScenarioRun
from .qa_sessions import local_to_utc

PLAN=ledger.ROOT/"experiments"/"perf-qual-001.json"
ID="PERF-QUAL-001"
DAYS=tuple(date(2019,1,7)+timedelta(days=i) for i in range(28))
ENGINES={"reference":ScenarioRun,"cached":FastScenarioRun,"grid":GridScenarioRun}


def scheduled(day):
    if day.weekday()>=5:
        return []
    t=int(local_to_utc(day,10).timestamp())*1000
    d=1 if day.toordinal()%2==0 else -1
    return [{"decision_ms":t,"reason":"signal",
             "directions":{"reversal":d,"continuation":-d,"long":1,"placebo":-1},
             "engineering_only":True}]


def canonical_hash(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,
        separators=(",",":"),allow_nan=False).encode()).hexdigest()


def content_hash(path):
    h=hashlib.sha256()
    with gzip.open(path,"rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):
            h.update(block)
    return h.hexdigest()


def replay(archive,cls,folder,days=DAYS):
    require(tuple(days)==DAYS,"Engineering calendar must remain fixed")
    folder.mkdir()
    clear_caches()
    start=time.perf_counter()
    loading=0.
    ticks=0
    decisions=[]
    coverage=[]
    runs={k:cls(v) for k,v in SCENARIOS.items()}
    with ExitStack() as stack:
        for k,r in runs.items():
            stream=stack.enter_context(gzip.open(folder/(k+"_marks.csv.gz"),
                "xt",encoding="utf-8",newline="",compresslevel=1))
            r.mark_writer=csv.writer(stream)
            r.mark_writer.writerow(["quote_ms","decision_ms",*ARMS])
        for day in days:
            before=time.perf_counter()
            status,n,stream=archive.day(day)
            quotes=list(stream)
            loading+=time.perf_counter()-before
            require(len(quotes)==n,"Daily tick count mismatch")
            ticks+=n
            rows=scheduled(day)
            decisions.extend(rows)
            coverage.append({"date":str(day),"status":status,"ticks":n})
            process_day(day,quotes,rows,runs)
        end=bounds(days[-1])[1]-1
        for r in runs.values():
            r.terminal(end)
    replay_seconds=time.perf_counter()-start-loading
    state={"decisions":decisions,"coverage":coverage,"scenarios":{}}
    counts={}
    for k,r in runs.items():
        state["scenarios"][k]={"records":r.records,"issues":r.issues,
            "counts":dict(r.counts),"paths":{a:vars(p) for a,p in r.paths.items()},
            "active":None if r.active is None else r.active.snapshot(end)}
        counts[k]={"orders":dict(r.counts),"issue_count":len(r.issues),
                   "mark_counts":{a:p.marks for a,p in r.paths.items()}}
        require(r.counts["signal"]==r.counts["closed"]+r.counts["entry_expired"]+
            r.counts["overlap"]+int(r.active is not None),"Order denominator mismatch")
    # Financial paths are used internally for exact comparison only. Retain
    # hashes and compressed audit marks privately, not aggregate performance.
    hashes={"state":canonical_hash(state),**{k:content_hash(folder/(k+"_marks.csv.gz"))
        for k in runs}}
    return {"ticks":ticks,"days":len(days),"groups":len(decisions),"counts":counts,
        "hashes":hashes,"loading_seconds":loading,"replay_seconds":replay_seconds,
        "total_seconds":time.perf_counter()-start}


def compare(results,expected_ticks=1801550):
    ref=results["reference"]
    for r in results.values():
        require(r["ticks"]==expected_ticks and r["days"]==28 and r["groups"]==20,
                "Engineering denominator mismatch")
        require(r["counts"]==ref["counts"] and r["hashes"]==ref["hashes"],
                "Exact historical equivalence failed")
        require(all(x["orders"].get("closed",0)>0 for x in r["counts"].values()),
                "No closed groups: vacuous qualification")
    return True


def run():
    plan=json.loads(PLAN.read_text(encoding="utf-8"))
    records=list(ledger.history())
    require(plan["id"]==ID and any(r["plan"]==ID and r["spec"]==plan for r in records),
            "Register exact engineering plan first")
    require(not any(r["plan"]==ID and r["attempt"] is not None for r in records),
            "Existing attempt; review before any repeat")
    plan_sha=digest(PLAN)
    code_sha=ledger.code_hash()
    require(digest(SOURCE/"manifest.json")==MANIFEST_SHA,"Manifest mismatch")
    archive=DiscoveryArchive()
    attempt=ledger.start(ID,{"plan_sha256":plan_sha,"manifest_sha256":MANIFEST_SHA,
        "source_attempt":SOURCE_ID,"user_attested_authorization":True})
    out=ledger.ROOT/"local"/"perf-qual-001"/"results"/attempt
    out.mkdir(parents=True)
    path=out/"report.json"
    results={}
    try:
        for name,cls in ENGINES.items():
            print("PERF-QUAL-001 "+name,flush=True)
            results[name]=replay(archive,cls,out/name)
        compare(results)
        require(digest(PLAN)==plan_sha and ledger.code_hash()==code_sha and
            digest(SOURCE/"manifest.json")==MANIFEST_SHA,"Provenance changed during run")
        report={"status":"engineering_exact_match","attempt":attempt,"source_attempt":SOURCE_ID,
            "plan_sha256":plan_sha,"code_sha256":code_sha,"manifest_sha256":MANIFEST_SHA,
            "engines":results,"speedup_total":{k:results["reference"]["total_seconds"]/v["total_seconds"]
                for k,v in results.items()},"limits":"One timing per engine, fixed order; OS cache effects possible. Fixed time-only order workload, no profitability inference, no deployment approval."}
        write_json(path,report)
        ledger.finish(attempt,"completed",{"report_sha256":digest(path),"qualification":"engineering_exact_match"})
    except BaseException as exc:
        write_json(path,{"status":"error","attempt":attempt,"detail":str(exc),"engines":results})
        ledger.finish(attempt,"error",{"report_sha256":digest(path),"error_type":type(exc).__name__})
        raise
    print(json.dumps({**report,"report":str(path),"report_sha256":digest(path)},indent=2))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--register",action="store_true")
    p.add_argument("--confirm-authorized",action="store_true")
    p.add_argument("--confirm-frozen",action="store_true")
    a=p.parse_args()
    if a.register:
        ledger.register(json.loads(PLAN.read_text(encoding="utf-8")))
        print("Registered "+ID)
        return
    if not a.confirm_authorized or not a.confirm_frozen:
        p.error("Confirm private data authorization and frozen tested implementation")
    run()


if __name__=="__main__":
    main()
