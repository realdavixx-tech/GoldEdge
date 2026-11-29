"""Fixed historical engineering qualification; no directional hypothesis execution."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import multiprocessing as mp
import time
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from contextlib import ExitStack
from pathlib import Path
from . import ledger
from .data_qa import SOURCE,SOURCE_ID,require
from .discovery_replay import DiscoveryArchive,bounds
from .hyp002_runner import MANIFEST_SHA
from .hyp004_core import ARMS,SCENARIOS
from .hyp004_runner import BreakoutRun,replay_day
from .fast_breakout import FastBreakoutRun
from .continuous_checkpoint import pack,restore,paths,segment
from .recovery_checkpoint import digest,save_checkpoint,load_checkpoint,atomic_json
from .perf_qual import DAYS,canonical_hash,content_hash
from .perf_qual_v3 import scheduled

ID="PERF-QUAL-003"
PLAN=ledger.ROOT/"experiments"/"perf-qual-003.json"
CHUNK=7


def load_day(archive,d):
    status,n,stream=archive.day(d)
    qs=list(stream)
    require(len(qs)==n,"Tick count mismatch")
    return qs,{"date":str(d),"status":status,"ticks":n}


def reference(archive,root):
    root.mkdir()
    start=time.perf_counter()
    runs={k:BreakoutRun(v) for k,v in SCENARIOS.items()}
    coverage=[]
    with ExitStack() as stack:
        for k,r in runs.items():
            f=stack.enter_context(gzip.open(root/(k+".gz"),"wt",encoding="utf-8",newline="",compresslevel=1))
            r.mark_writer=csv.writer(f)
            r.mark_writer.writerow(["quote_ms","decision_ms",*ARMS])
        for d in DAYS:
            qs,c=load_day(archive,d)
            coverage.append(c)
            replay_day(d,qs,scheduled(d),runs)
        for r in runs.values():
            r.terminal(bounds(DAYS[-1])[1]-1)
    return {"state":canonical_hash(pack(runs)),"marks":{k:content_hash(root/(k+".gz")) for k in runs},
            "ticks":sum(c["ticks"] for c in coverage),"coverage":coverage,
            "counts":{k:dict(r.counts) for k,r in runs.items()},"seconds":time.perf_counter()-start}


def run_chain(archive,root,identity,crash_index=None):
    """Only load missing chunks; validate committed audit and coverage chain."""
    root.mkdir(parents=True,exist_ok=True)
    start=time.perf_counter()
    state=pack({k:FastBreakoutRun(v) for k,v in SCENARIOS.items()})
    previous=None
    coverage=[]
    reused=0
    missing=False
    for i,offset in enumerate(range(0,len(DAYS),CHUNK)):
        days=DAYS[offset:offset+CHUNK]
        key={**identity,"previous":previous,"dates":[str(d) for d in days]}
        path=root/f"{i:06d}.json"
        meta=root/f"{i:06d}-coverage.json"
        # Coverage is written before the worker; bind its hash into checkpoint identity.
        if path.exists():
            require(not missing,"Checkpoint chain gap")
            rows=json.loads(meta.read_bytes())
            reused+=1
        else:
            missing=True
            rows=[]
            items=[]
            for d in days:
                qs,c=load_day(archive,d)
                rows.append(c)
                items.append({"date":str(d),"quotes":[[q.ts,q.bid,q.ask] for q in qs],"row":scheduled(d)})
            atomic_json(meta,rows)
        require([r["date"] for r in rows]==key["dates"],"Coverage calendar mismatch")
        key["coverage_sha256"]=digest(meta)
        if not path.exists():
            with ProcessPoolExecutor(max_workers=1,mp_context=mp.get_context("spawn")) as pool:
                require(pool.submit(segment,root,i,key,state,items,i==crash_index).result()==i,"Worker index mismatch")
        payload=load_checkpoint(path,key,paths(root,i))
        require(payload["index"]==i,"Checkpoint index mismatch")
        state=payload["state"]
        previous=digest(path)
        coverage.extend(rows)
    runs=restore(state)
    for r in runs.values():
        r.terminal(bounds(DAYS[-1])[1]-1)
    hashes={}
    for k in runs:
        h=hashlib.sha256()
        header=io.StringIO(newline="")
        csv.writer(header).writerow(["quote_ms","decision_ms",*ARMS])
        h.update(header.getvalue().encode())
        for i in range((len(DAYS)+CHUNK-1)//CHUNK):
            with gzip.open(paths(root,i)[k],"rb") as f:
                for block in iter(lambda:f.read(1024*1024),b""):
                    h.update(block)
        hashes[k]=h.hexdigest()
    return {"state":canonical_hash(pack(runs)),"marks":hashes,"coverage":coverage,
            "ticks":sum(c["ticks"] for c in coverage),"counts":{k:dict(r.counts) for k,r in runs.items()},
            "seconds":time.perf_counter()-start,"reused":reused}


def compare(ref,resumed):
    require(ref["ticks"]==1801550 and len(ref["coverage"])==28,"Historical denominator mismatch")
    require(all(v.get("signal")==20 and v.get("closed",0)>0 for v in ref["counts"].values()),"Vacuous engineering workload")
    require(all(ref[k]==resumed[k] for k in ("state","marks","coverage","ticks","counts")),"Continuous exact mismatch")
    require(resumed["reused"]==1,"Expected one preserved chunk")


def run():
    plan=json.loads(PLAN.read_bytes())
    records=list(ledger.history())
    require(any(r["plan"]==ID and r["spec"]==plan for r in records),"Register exact plan")
    require(not any(r["plan"]==ID and r["attempt"] for r in records),"Existing attempt")
    require(digest(SOURCE/"manifest.json")==MANIFEST_SHA,"Manifest mismatch")
    archive=DiscoveryArchive()
    identity={"purpose":ID,"source":SOURCE_ID,"manifest":MANIFEST_SHA,"code":ledger.code_hash(),"plan":digest(PLAN),"chunk":CHUNK}
    attempt=ledger.start(ID,identity)
    root=ledger.ROOT/"local"/ID.lower()/"results"/attempt
    root.mkdir(parents=True)
    results={}
    try:
        print(ID+" reference",flush=True)
        results["reference"]=reference(archive,root/"reference")
        print(ID+" forced worker exit in chunk 2",flush=True)
        start=time.perf_counter()
        try:
            run_chain(archive,root/"segments",identity,1)
        except BrokenProcessPool:
            require((root/"segments"/"000000.json").exists() and not (root/"segments"/"000001.json").exists(),"Unexpected crash boundary")
        else:
            raise ValueError("Forced crash did not occur")
        interrupted_seconds=time.perf_counter()-start
        before=digest(root/"segments"/"000000.json")
        print(ID+" resume",flush=True)
        results["resumed"]=run_chain(archive,root/"segments",identity)
        compare(results["reference"],results["resumed"])
        require(before==digest(root/"segments"/"000000.json"),"Committed checkpoint rewritten")
        require(ledger.code_hash()==identity["code"] and digest(PLAN)==identity["plan"] and digest(SOURCE/"manifest.json")==MANIFEST_SHA,"Provenance changed")
        report={"status":"engineering_exact_match","attempt":attempt,"identity":identity,"engines":results,
                "interrupted_seconds":interrupted_seconds,"limits":"Fixed engineering schedule; no profitability inference; sequential dependent chunks; no full archive qualification."}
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
        ledger.register(json.loads(PLAN.read_bytes()))
        print("Registered "+ID)
    elif a.confirm_authorized and a.confirm_frozen:
        run()
    else:
        p.error("Explicit authorization and frozen implementation required")


if __name__=="__main__":
    main()
