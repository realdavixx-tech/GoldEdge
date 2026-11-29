"""Synthetic qualification of checkpointed breakout jobs, not historical CLI."""
import argparse
import csv
import gzip
import hashlib
import json
import time
from contextlib import ExitStack
from datetime import date
from pathlib import Path
from .execution import Quote,check
from .benchmark_breakout import fixture,replay
from .fast_breakout import FastBreakoutRun
from .hyp004_runner import BreakoutRun,replay_day,summarize,local_date
from .hyp004_core import ARMS,SCENARIOS
from .checkpoint_batches import ordered_batches
from .discovery_replay import bounds
from .fast_replay import LocalDayCache
from .recovery_checkpoint import encode


class RelativeBreakout(FastBreakoutRun):
    def __init__(self,scenario):
        super().__init__(scenario)
        self.relative=[]
    def quote(self,q):
        if self.active is None:
            return
        m=self.active
        m.step(q)
        if all(r.entry is not None for r in m.replays.values()):
            self.relative.append([q.ts,m.decision_ms,[m.replays[a].last_mark for a in ARMS]])
        if any(r.exit is not None or r.expired for r in m.unique.values()):
            self.finish(q.ts)


def job(item):
    d=date.fromisoformat(item["date"])
    qs=[Quote(*q) for q in item["quotes"]]
    runs={k:RelativeBreakout(v) for k,v in SCENARIOS.items()}
    replay_day(d,qs,item["row"],runs)
    return {k:{"active":r.active is not None,"issues":r.issues,
               "counts":dict(r.counts),"records":r.records,"marks":r.relative}
            for k,r in runs.items()}


def items(data):
    for d,qs,row in data:
        yield {"date":str(d),"quotes":[[q.ts,q.bid,q.ask] for q in qs],"row":row}


def reduce_day(run,d,result,writer,cache):
    check(not result["active"] and not result["issues"],"Unsafe independent batch; continuous replay required")
    run.day(d)
    closed={}
    for rec in result["records"]:
        if rec["status"]=="closed":
            t=rec["arms"]["long"]["exit"][0]
            check(t not in closed,"Duplicate close")
            closed[t]=rec
    for t,decision,relative in result["marks"]:
        check(cache.get(t)==d,"Cross-day mark; continuous replay required")
        for a,pnl in zip(ARMS,relative,strict=True):
            p=run.paths[a]
            p.mark(d,p.balance+pnl)
        writer.writerow([t,decision,*(run.paths[a].equity for a in ARMS)])
        if t in closed:
            rec=closed.pop(t)
            for a in ARMS:
                run.paths[a].settle(d,rec["arms"][a]["net_closed_pnl"])
    check(not closed,"Missing closing mark")
    run.records.extend(result["records"])
    run.counts.update(result["counts"])


def checkpoint_replay(data,root,workers=4,crash_index=None):
    root=Path(root)
    root.mkdir(parents=True,exist_ok=True)
    identity={"purpose":"synthetic_breakout","dataset_sha256":hashlib.sha256(
        encode(list(items(data)))).hexdigest()}
    runs={k:BreakoutRun(v) for k,v in SCENARIOS.items()}
    cache=LocalDayCache()
    # Reduction always restarts from initial capital; completed worker jobs are reused.
    # Output files are disposable synthetic reduction artifacts, not checkpoints.
    with ExitStack() as stack:
        writers={}
        for k in runs:
            f=stack.enter_context(gzip.open(root/(k+".gz"),"wt",encoding="utf-8",newline="",compresslevel=1))
            writers[k]=csv.writer(f)
            writers[k].writerow(["quote_ms","decision_ms",*ARMS])
        batches=ordered_batches(job,items(data),root/"batches",identity,workers,crash_index)
        try:
            for i,result in batches:
                d=data[i][0]
                for k,r in runs.items():
                    reduce_day(r,d,result[k],writers[k],cache)
        finally:
            batches.close()
        for r in runs.values():
            r.terminal(bounds(data[-1][0])[1]-1)
    dates=[str(d) for d,_,_ in data if d.weekday()<5]
    out={}
    for k,r in runs.items():
        h=hashlib.sha256()
        with gzip.open(root/(k+".gz"),"rb") as f:
            for block in iter(lambda:f.read(1024*1024),b""):
                h.update(block)
        out[k]={"records":r.records,"issues":r.issues,"counts":dict(r.counts),
                "paths":{a:vars(p) for a,p in r.paths.items()},
                "summary":summarize(r,dates),"marks_sha256":h.hexdigest()}
    # Normalize JSON tuples/lists for exact serialized comparisons.
    return json.loads(encode(out))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--days",type=int,default=10)
    p.add_argument("--ticks-per-trade",type=int,default=10000)
    p.add_argument("--workers",type=int,default=4)
    p.add_argument("--pattern",choices=("diverse","repeated"),default="diverse")
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    data=fixture(a.days,a.ticks_per_trade,a.pattern)
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        start=time.perf_counter()
        ref=json.loads(encode(replay(data,BreakoutRun,Path(tmp)/"ref")))
        reference=time.perf_counter()-start
    start=time.perf_counter()
    actual=checkpoint_replay(data,a.output,a.workers)
    elapsed=time.perf_counter()-start
    check(actual==ref,"Checkpoint replay exact equivalence failed")
    print(json.dumps({"status":"synthetic_exact_match","workers":a.workers,
        "reference_seconds":reference,"checkpoint_seconds":elapsed,
        "speedup":reference/elapsed,"limits":"Synthetic only; existing verified jobs may be reused; no historical inference."},indent=2))


if __name__=="__main__":
    main()
