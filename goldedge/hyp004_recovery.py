"""One explicitly authorized HYP-004 recovery; no broker or reserved data."""
import argparse
import csv
import gzip
import json
import os
import platform
import shutil
import sys
import time
import multiprocessing as mp
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack,contextmanager
from . import ledger
from . import hyp004_runner as h
from .continuous_checkpoint import pack,restore,paths
from .fast_breakout import FastBreakoutRun
from .recovery_checkpoint import ATTEMPT,FILES,digest,atomic_json,save_checkpoint,load_checkpoint
from .data_qa import require
from .discovery_replay import DiscoveryArchive,bounds
from .perf_qual_continuous import ID as QUAL_ID

CHUNK=7
QUAL_ATTEMPT="ecdd00a5-8a77-448c-8408-2f2d54f96358"
QUAL_SHA="2f4fd8d7eac96fffacc52092d7bf585b8d48ac184344510322ff8af9918bd1fc"

@contextmanager
def controller_lock(path):
    # OS releases advisory lock when controller exits. All controllers use same file.
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("a+b") as f:
        if f.tell()==0:
            f.write(b"0")
            f.flush()
        f.seek(0)
        if os.name=="nt":
            import msvcrt
            msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield


def authorize(records,plan,base=h.BASE,qual_root=None):
    require(plan["id"]==h.ID,"Wrong plan")
    attempts=[r for r in records if r["plan"]==h.ID and r["attempt"]]
    require(len(attempts) in (1,2),"Unexpected HYP-004 attempt count")
    old=[r for r in attempts if r["attempt"]==ATTEMPT]
    require(len(old)==1 and old[0]["status"]=="error" and old[0]["spec"]==plan,"Original attempt not preserved")
    old=old[0]
    incident=base/(ATTEMPT+".incident.json")
    sha=digest(incident)
    require(old["evidence"]["incident_sha256"]==sha and old["metadata"]["manifest_sha256"]==h.MANIFEST_SHA and old["metadata"]["coverage_report_sha256"]==h.REPORT_SHA and old["metadata"]["coverage_days_sha256"]==h.DAYS_SHA,"Incident provenance mismatch")
    e=json.loads(incident.read_bytes())
    require(e["attempt"]==ATTEMPT and e["classification"]=="operator_reported_native_crash" and
            e["strategy_conclusion"] is None and e["original_metadata"]==old["metadata"],"Incident mismatch")
    require(set(e["files"])==set(FILES),"Incident file set mismatch")
    for name in FILES:
        p=base/ATTEMPT/name
        require(p.stat().st_size==e["files"][name]["bytes"] and digest(p)==e["files"][name]["sha256"],"Original partial changed")
    q=[r for r in records if r["plan"]==QUAL_ID and r["attempt"]==QUAL_ATTEMPT]
    require(len(q)==1 and q[0]["status"]=="completed" and q[0]["evidence"]["report_sha256"]==QUAL_SHA,"Continuous qualification missing")
    root=qual_root or ledger.ROOT/"local"/QUAL_ID.lower()/"results"/QUAL_ATTEMPT
    require(digest(root/"report.json")==QUAL_SHA,"Qualification report changed")
    newer=[r for r in attempts if r["attempt"]!=ATTEMPT]
    return old,sha,newer


def artifact_paths(root,i):
    return {**paths(root,i),"decisions":root/f"{i:06d}-decisions.jsonl"}


def worker(root,i,key,state,days):
    """Load each immutable day in child; commit state and audit only after entire chunk."""
    import faulthandler
    faulthandler.enable()
    archive=DiscoveryArchive()
    coverage=h.bind_coverage(list(ledger.history()))
    runs=restore(state)
    artifacts=artifact_paths(root,i)
    ticks=0
    counts=Counter()
    dates=[]
    with ExitStack() as stack:
        f=stack.enter_context(artifacts["decisions"].open("w",encoding="utf-8",newline=""))
        for k,r in runs.items():
            stream=stack.enter_context(gzip.open(artifacts[k],"wt",encoding="utf-8",newline="",compresslevel=1))
            r.mark_writer=csv.writer(stream)
        for d in days:
            status,n,stream=archive.day(d)
            qs=list(stream)
            require(len(qs)==n,"Daily tick count mismatch")
            ticks+=n
            row=None
            if d.weekday()<5:
                dates.append(str(d))
                row=h.decision(d,qs,status,coverage[str(d)])
                counts[row["reason"]]+=1
                f.write(json.dumps(row,allow_nan=False)+"\n")
            h.replay_day(d,qs,row,runs)
    for p in artifacts.values():
        with p.open("r+b") as f:
            os.fsync(f.fileno())
    save_checkpoint(root/f"{i:06d}.json",key,i,
                    {"runs":pack(runs),"ticks":ticks,"dates":dates,"counts":dict(counts)},artifacts)
    return i


def chain(root,identity,days=h.DAYS,execute=None):
    """Resume only committed prefix; never skip missing days. Single controller."""
    root.mkdir(parents=True,exist_ok=True)
    state=pack({k:FastBreakoutRun(v) for k,v in h.SCENARIOS.items()})
    previous=None
    ticks=0
    dates=[]
    counts=Counter()
    total=(len(days)+CHUNK-1)//CHUNK
    # Reject a hole before launching any worker or overwriting a fragment.
    present=[(root/f"{i:06d}.json").exists() for i in range(total)]
    require(present==sorted(present,reverse=True),"Checkpoint chain gap")
    for i,offset in enumerate(range(0,len(days),CHUNK)):
        chunk=days[offset:offset+CHUNK]
        key={**identity,"previous":previous,"dates":[str(d) for d in chunk]}
        p=root/f"{i:06d}.json"
        if not p.exists():
            if execute is None:
                with ProcessPoolExecutor(max_workers=1,mp_context=mp.get_context("spawn")) as pool:
                    require(pool.submit(worker,root,i,key,state,chunk).result()==i,"Worker index mismatch")
            else:
                execute(root,i,key,state,chunk)
        result=load_checkpoint(p,key,artifact_paths(root,i))
        require(result["index"]==i,"Checkpoint index mismatch")
        s=result["state"]
        require(s["dates"]==[str(d) for d in chunk if d.weekday()<5] and
                sum(s["counts"].values())==len(s["dates"]) and s["ticks"]>=0,"Chunk denominator mismatch")
        state=s["runs"]
        ticks+=s["ticks"]
        dates.extend(s["dates"])
        counts.update(s["counts"])
        previous=digest(p)
        if (i+1)%10==0 or i+1==total:
            print(f"HYP-004 recovery {min(offset+CHUNK,len(days))}/{len(days)} days committed",flush=True)
    runs=restore(state)
    for r in runs.values():
        r.terminal(bounds(days[-1])[1]-1)
        require(r.counts["signal"]==counts["signal"],"Signal denominator mismatch")
    return runs,ticks,dates,counts,previous


def assemble(root,out,days=h.DAYS):
    total=(len(days)+CHUNK-1)//CHUNK
    with (out/"decisions.jsonl").open("wb") as f:
        for i in range(total):
            with artifact_paths(root,i)["decisions"].open("rb") as src:
                shutil.copyfileobj(src,f)
    for k in h.SCENARIOS:
        # Multiple valid gzip members; one CSV header only.
        target=out/(k+"_active_marks.csv.gz")
        with gzip.open(target,"wt",encoding="utf-8",newline="",compresslevel=1) as f:
            csv.writer(f).writerow(["quote_ms","decision_ms",*h.ARMS])
        with target.open("ab") as f:
            for i in range(total):
                with artifact_paths(root,i)[k].open("rb") as src:
                    shutil.copyfileobj(src,f)


def run(resume):
    with controller_lock(h.BASE/"recovery.lock"):
        plan=json.loads(h.PLAN.read_bytes())
        records=list(ledger.history())
        old,incident,newer=authorize(records,plan)
        plan_sha=digest(h.PLAN)
        require(old["metadata"]["plan_sha256"]==plan_sha,"Frozen plan changed")
        require(digest(h.SOURCE/"manifest.json")==h.MANIFEST_SHA,"Manifest mismatch")
        h.bind_coverage(records)
        DiscoveryArchive()
        import polars
        identity={"recovery_of":ATTEMPT,"incident_sha256":incident,"qualification_sha256":QUAL_SHA,
                  "plan_sha256":plan_sha,"code_sha256":ledger.code_hash(),"manifest_sha256":h.MANIFEST_SHA,
                  "coverage_report_sha256":h.REPORT_SHA,"coverage_days_sha256":h.DAYS_SHA,
                  "source_attempt":h.SOURCE_ID,"chunk_days":CHUNK,"python":sys.version,
                  "platform":platform.platform(),"polars":polars.__version__}
        if resume:
            require(len(newer)==1 and newer[0]["status"]=="unfinished","No unfinished recovery")
            attempt=newer[0]["attempt"]
            require(newer[0]["metadata"]["recovery_identity"]==identity,"Recovery identity changed")
        else:
            require(not newer,"Recovery already exists; use explicit resume")
            attempt=ledger.start(h.ID,{"recovery_identity":identity,"user_attested_authorization":True})
        out=h.BASE/attempt
        out.mkdir(parents=True,exist_ok=True)
        require(not (out/"report.json").exists(),"Final report already exists; reconcile ledger manually, no repeat evaluation")
        print("HYP-004 recovery attempt "+attempt,flush=True)
        start=time.monotonic()
        # An interrupted controller leaves this same attempt unfinished. No automatic retry.
        runs,ticks,dates,counts,tail=chain(out/"segments",{**identity,"attempt":attempt})
        require(ticks==299464400 and dates==[str(d) for d in h.DAYS if d.weekday()<5] and len(dates)==1827,"Archive denominator mismatch")
        assemble(out/"segments",out)
        h.preserve(out,runs)
        require(ledger.code_hash()==identity["code_sha256"] and digest(h.PLAN)==plan_sha and
                digest(h.SOURCE/"manifest.json")==h.MANIFEST_SHA,"Provenance changed")
        h.bind_coverage(list(ledger.history()))
        authorize(list(ledger.history()),plan)
        # Never expose a result before the full denominator and provenance gates.
        result=h.evaluate(runs,dates)
        winner="breakout" if result["status"]=="accepted" else None
        report={**result,"attempt":attempt,"recovery_identity":identity,"checkpoint_tail_sha256":tail,
                "ticks":ticks,"weekday_rows":len(dates),"signal_counts":dict(counts),
                "scenario_counts":{k:dict(r.counts) for k,r in runs.items()},
                "provisional_candidate":winner,"files":{p.name:digest(p) for p in out.iterdir() if p.is_file() and p.name!="report.json"},
                "invocation_seconds":time.monotonic()-start,"trading_suitability":"inconclusive",
                "limitations":"Discovery only; bounded engine qualification, no FTMO or deployment approval. Fixed size, hypothetical costs and no protective stop."}
        atomic_json(out/"report.json",report)
        ledger.finish(attempt,result["status"],{"report_sha256":digest(out/"report.json"),"recovery_of":ATTEMPT,
                      "candidate":winner,"trading_suitability":"inconclusive"})
        print(json.dumps({**report,"report_sha256":digest(out/"report.json")},indent=2))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--start-recovery",action="store_true")
    mode.add_argument("--resume",action="store_true")
    p.add_argument("--confirm-authorized",action="store_true")
    p.add_argument("--confirm-frozen",action="store_true")
    p.add_argument("--confirm-process-stopped",action="store_true")
    a=p.parse_args()
    if not (a.confirm_authorized and a.confirm_frozen and a.confirm_process_stopped):
        p.error("Explicit authorization, frozen code and stopped previous processes required")
    run(a.resume)


if __name__=="__main__":
    main()
