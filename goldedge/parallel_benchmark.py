"""Synthetic-only multicore benchmark; no archive, ledger or historical runs."""
import argparse
import csv
import json
import multiprocessing as mp
import time
from concurrent.futures import ProcessPoolExecutor
from .benchmark_replay import fixture, replay_fixture, HashSink
from .fast_replay import FastScenarioRun, clear_caches
from .hyp002_core import SCENARIOS, day_signals
from .hyp002_runner import process_day, metrics
from .discovery_replay import bounds
from .hyp002_stats import LENGTHS, paired_bootstrap
from .execution import check


def scenario_job(args):
    name,days,ticks,pattern=args
    clear_caches()
    dataset=fixture(days,ticks,pattern)
    sink=HashSink()
    run=FastScenarioRun(SCENARIOS[name],csv.writer(sink))
    dates=[]
    decisions=[]
    for d,qs in dataset:
        rows=list(day_signals(d,qs))
        decisions.extend(rows)
        if d.weekday()<5:
            dates.append(str(d))
        process_day(d,qs,rows,{name:run})
    run.terminal(bounds(dataset[-1][0])[1]-1)
    return name,decisions,{"records":run.records,"issues":run.issues,
        "counts":dict(run.counts),"paths":{a:vars(p) for a,p in run.paths.items()},
        "metrics":metrics(run,dates),"marks_sha256":sink.hash.hexdigest(),"mark_rows":sink.lines}


def bootstrap_job(args):
    values,length,replicates=args
    return str(length),paired_bootstrap(values,length,replicates=replicates)


def dispatch(fn,jobs,workers):
    check(type(workers) is int and 1<=workers<=16,"Workers must be 1..16")
    if workers==1:
        return [fn(j) for j in jobs]
    with ProcessPoolExecutor(max_workers=min(workers,len(jobs)),
                             mp_context=mp.get_context("spawn")) as pool:
        return list(pool.map(fn,jobs))


def parallel_replay(days,ticks,pattern,workers):
    results=dispatch(scenario_job,[(k,days,ticks,pattern) for k in SCENARIOS],workers)
    decisions=results[0][1]
    check(all(r[1]==decisions for r in results),"Scenario decision mismatch")
    return {"decisions":decisions,"scenarios":{k:r for k,_,r in results}}


def parallel_bootstrap(values,replicates,workers):
    return dict(dispatch(bootstrap_job,[(values,n,replicates) for n in LENGTHS],workers))


def benchmark(days,ticks,pattern,replicates,workers):
    dataset=fixture(days,ticks,pattern)
    clear_caches()
    reference=replay_fixture(dataset,FastScenarioRun)
    values={"reversal":[float((i*17)%41-20) for i in range(1827)],
            "continuation":[float((i*23)%37-18) for i in range(1827)]}
    replay_times={}
    stats_times={}
    expected=None
    for w in workers:
        start=time.perf_counter()
        result=parallel_replay(days,ticks,pattern,w)
        replay_times[str(w)]=time.perf_counter()-start
        check(result==reference,"Parallel scenario equivalence failed")
        start=time.perf_counter()
        stats=parallel_bootstrap(values,replicates,w)
        stats_times[str(w)]=time.perf_counter()-start
        if expected is None:
            expected=stats
        check(stats==expected,"Parallel bootstrap equivalence failed")
    return {"status":"synthetic_exact_match","workers":workers,"days":days,
        "ticks_per_trade":ticks,"pattern":pattern,"bootstrap_replicates":replicates,
        "replay_seconds":replay_times,"bootstrap_seconds":stats_times,
        "replay_speedup":{k:replay_times["1"]/v for k,v in replay_times.items()},
        "bootstrap_speedup":{k:stats_times["1"]/v for k,v in stats_times.items()},
        "limits":"Includes process startup and synthetic fixture generation. Two replay tasks and four bootstrap tasks maximum concurrency; no historical I/O or qualification."}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--days",type=int,default=3)
    p.add_argument("--ticks-per-trade",type=int,default=3000)
    p.add_argument("--pattern",choices=("repeated","diverse"),default="diverse")
    p.add_argument("--replicates",type=int,default=2000)
    p.add_argument("--workers",type=int,nargs="+",default=[1,2,4])
    a=p.parse_args()
    check(a.workers[0]==1 and len(set(a.workers))==len(a.workers),"Start worker list at 1; no duplicates")
    check(1<=a.replicates<=20000,"Replicates must be 1..20000")
    print(json.dumps(benchmark(a.days,a.ticks_per_trade,a.pattern,a.replicates,a.workers),indent=2))


if __name__=="__main__":
    mp.freeze_support()
    main()
