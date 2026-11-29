"""Synthetic-only bounded daily execution batching with serial carry fallback.

Workers never compute independent account balances. They return relative
liquidation marks and exact execution records. The parent applies the original
floating-point balance addition and risk updates in chronological order.
No archive or registry access.
"""
import argparse
import csv
import json
import multiprocessing as mp
import time
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from datetime import timedelta
from .execution import check
from .hyp002_core import ARMS,SCENARIOS,day_signals
from .hyp002_runner import ScenarioRun,process_day,metrics,local_date
from .fast_replay import FastScenarioRun,LocalDayCache,clear_caches
from .benchmark_replay import fixture,replay_fixture,HashSink
from .discovery_replay import bounds


class RelativeCapture(FastScenarioRun):
    """Capture the exact pre-settlement relative mark, not equity minus balance."""
    def __init__(self,scenario):
        super().__init__(scenario)
        self.relative=[]
        self.day_key=LocalDayCache()
    def quote(self,q):
        if self.active is None:
            return
        m=self.active
        m.step(q)
        if all(r.entry is not None for r in m.replays.values()):
            self.relative.append((q.ts,m.decision_ms,
                                  tuple(m.replays[a].last_mark for a in ARMS)))
        # Only execution state and terminal records matter in workers.
        if any(r.exit is not None or r.expired for r in m.unique.values()):
            self.finish(q.ts)


def day_job(item):
    d,qs=item
    signals=list(day_signals(d,qs))
    runs={k:RelativeCapture(v) for k,v in SCENARIOS.items()}
    process_day(d,qs,signals,runs)
    # Do NOT artificially expire an order at UTC day end.
    # Any active order requires original continuous serial handling.
    return d,signals,{k:{"active":r.active is not None,"issues":r.issues,
        "counts":dict(r.counts),"records":r.records,"marks":r.relative}
        for k,r in runs.items()}


def validate_dataset(dataset):
    check(len(dataset)>0,"Empty dataset")
    check(all(b[0]==a[0]+timedelta(days=1) for a,b in zip(dataset,dataset[1:])),
          "Calendar must be consecutive")
    for d,qs in dataset:
        lo,hi=bounds(d)
        check(all(lo<=q.ts<hi for q in qs),"Quote outside date")
        check(all(a.ts<b.ts for a,b in zip(qs,qs[1:])),"Nonchronological quote")


def ordered_jobs(dataset,workers):
    """At most two jobs per worker in flight, consume in input order."""
    check(type(workers) is int and 1<=workers<=16,"Workers must be 1..16")
    if workers==1:
        for item in dataset:
            yield day_job(item)
        return
    with ProcessPoolExecutor(max_workers=workers,mp_context=mp.get_context("spawn")) as pool:
        pending=deque()
        iterator=iter(dataset)
        for _ in range(2*workers):
            item=next(iterator,None)
            if item is None:
                break
            pending.append(pool.submit(day_job,item))
        while pending:
            result=pending.popleft().result()
            item=next(iterator,None)
            if item is not None:
                pending.append(pool.submit(day_job,item))
            yield result


def reduce_day(run,sink,d,result):
    """Exact chronological addition in parent, including closing mark and settlement."""
    check(not result["active"] and not result["issues"],"Unsafe independent day")
    run.day(d)
    closed={}
    for rec in result["records"]:
        if rec["status"]=="closed":
            t=rec["arms"]["long"]["exit"][0]
            check(t not in closed,"Duplicate close")
            closed[t]=rec
    writer=csv.writer(sink)
    for t,decision,relative in result["marks"]:
        check(local_date(t)==d,"Cross-day mark requires fallback")
        for a,pnl in zip(ARMS,relative,strict=True):
            p=run.paths[a]
            p.mark(d,p.balance+pnl)
        writer.writerow([t,decision,*(run.paths[a].equity for a in ARMS)])
        if t in closed:
            rec=closed.pop(t)
            for a in ARMS:
                run.paths[a].settle(d,rec["arms"][a]["net_closed_pnl"])
    check(not closed,"Missing closing marks")
    run.records.extend(result["records"])
    run.counts.update(result["counts"])


def batch_replay(dataset,workers=1):
    validate_dataset(dataset)
    sinks={k:HashSink() for k in SCENARIOS}
    runs={k:ScenarioRun(v) for k,v in SCENARIOS.items()}
    dates=[]
    signals=[]
    jobs=ordered_jobs(dataset,workers)
    fallback=False
    try:
        for d,rows,results in jobs:
            # Conservative whole-run fallback: no partial speculative accounting
            # survives a carry or overlap. Never reset an unresolved position.
            if any(r["active"] or r["issues"] or
                   any(local_date(t)!=d for t,_,_ in r["marks"])
                   for r in results.values()):
                fallback=True
                break
            signals.extend(rows)
            if d.weekday()<5:
                dates.append(str(d))
            for k,r in runs.items():
                reduce_day(r,sinks[k],d,results[k])
    finally:
        jobs.close()
    if fallback:
        clear_caches()
        return replay_fixture(dataset,FastScenarioRun),True
    return {"decisions":signals,"scenarios":{
        k:{"records":r.records,"issues":r.issues,"counts":dict(r.counts),
           "paths":{a:vars(p) for a,p in r.paths.items()},"metrics":metrics(r,dates),
           "marks_sha256":sinks[k].hash.hexdigest(),"mark_rows":sinks[k].lines}
        for k,r in runs.items()}},False


def benchmark(days,ticks,pattern,workers):
    check(workers and workers[0]==1 and len(set(workers))==len(workers),"Start at 1, unique workers")
    dataset=fixture(days,ticks,pattern)
    clear_caches()
    start=time.perf_counter()
    reference=replay_fixture(dataset,ScenarioRun)
    reference_seconds=time.perf_counter()-start
    times={}
    for w in workers:
        start=time.perf_counter()
        result,fallback=batch_replay(dataset,w)
        times[str(w)]=time.perf_counter()-start
        check(not fallback,"Normal fixture unexpectedly required fallback")
        check(result==reference,"Batch exact equivalence failed")
    return {"status":"synthetic_exact_match","days":days,"pattern":pattern,
            "quotes":sum(len(qs) for _,qs in dataset),"reference_seconds":reference_seconds,
            "batch_seconds":times,"speedup_vs_reference":{k:reference_seconds/v for k,v in times.items()},
            "limits":"Synthetic only, one timing per worker count, includes serialization and process startup; no historical I/O, gzip or inference. Parent serial risk reduction may dominate. Whole-run serial fallback on unsafe carry."}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--days",type=int,default=10)
    p.add_argument("--ticks-per-trade",type=int,default=3000)
    p.add_argument("--pattern",choices=("repeated","diverse"),default="diverse")
    p.add_argument("--workers",type=int,nargs="+",default=[1,2,4,8,16])
    a=p.parse_args()
    print(json.dumps(benchmark(a.days,a.ticks_per_trade,a.pattern,a.workers),indent=2))


if __name__=="__main__":
    mp.freeze_support()
    main()
