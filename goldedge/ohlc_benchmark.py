"""Synthetic-only worker scaling benchmark for the exact OHLC batch replay.

Uses the actual fixed manifest, strategy evaluator, simulator, CSV writer and
spawn scheduler, but invented OHLC observations. Does not read historical data
or write a research ledger. Compare byte hashes and metrics across worker counts.
"""
import argparse
from datetime import date,timedelta
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import random
from tempfile import TemporaryDirectory
import time

from .continuous_full import digest
from .historical_acquisition import write_json_atomic
from .ohlc_archive import WINDOWS,MINUTES
from .ohlc_parallel import cached_grids,trial_job,worker_results
from .ohlc_screen import BLOCKED
from .ohlc_signals import load_trials


def synthetic_bars(symbol,tf,days):
    seed=int.from_bytes(sha256((symbol+tf).encode()).digest()[:8],"big")
    rng=random.Random(seed)
    level,scale={"XAUUSD":(2000.,8.),"US100":(13000.,40.),"EURUSD":(1.1,.0015)}[symbol]
    count=WINDOWS[symbol][3]//MINUTES[tf]
    step=MINUTES[tf]*60000
    rows=[]
    d=date(2015,1,1)
    for day_index in range(days):
        while d.weekday()>=5:
            d+=timedelta(days=1)
        if d.year>2021:
            raise ValueError("Synthetic benchmark exceeds discovery-shaped calendar")
        start=(d-date(1970,1,1)).days*86400000+9*3600000
        for i in range(count):
            o=level
            c=max(scale*10,o+scale*(rng.uniform(-1,1)+.3*math.sin(day_index/13)))
            h=max(o,c)+scale*rng.uniform(.1,.8)
            l=min(o,c)-scale*rng.uniform(.1,.8)
            level=c
            a=start+i*step
            rows.append(dict(day=str(d),open_ms=a,close_ms=a+step,session_bar=i+1,
                             session_last=i==count-1,O=o,H=h,L=l,C=c,coverage="ready"))
        d+=timedelta(days=1)
    return rows


def benchmark(root,days,worker_counts):
    trials={key:s for key,s in load_trials().items() if key not in BLOCKED}
    inputs={}
    for symbol in sorted({s["instrument"] for s in trials.values()}):
        frames=sorted({s["timeframe"] for s in trials.values() if s["instrument"]==symbol})
        path=root/(symbol+".json")
        write_json_atomic(path,{tf:synthetic_bars(symbol,tf,days) for tf in frames})
        inputs[symbol]=(path,digest(path))
    reference=None
    baseline=None
    reports=[]
    for i,workers in enumerate(worker_counts):
        output=root/f"run-{i}"
        output.mkdir()
        jobs=[(key,s,*inputs[s["instrument"]],output,{"id":key}) for key,s in trials.items()]
        jobs.sort(key=lambda job:(job[1]["instrument"],job[1]["timeframe"],job[0]))
        cached_grids.cache_clear()
        started=time.perf_counter()
        results={key:r for key,r,_ in worker_results(trial_job,jobs,workers,1)}
        elapsed=time.perf_counter()-started
        fingerprint=sha256(json.dumps(results,sort_keys=True,separators=(",",":"),
                                      allow_nan=False).encode()).hexdigest()
        if reference is None:
            reference=fingerprint
            baseline=elapsed
        if fingerprint!=reference or len(results)!=len(trials):
            raise ValueError("Worker count changed results or artifact hashes")
        row={"workers":workers,"seconds":elapsed,"speedup":baseline/elapsed,
             "exact":True,"fingerprint":fingerprint}
        reports.append(row)
        print(json.dumps(row),flush=True)
    best=min(reports,key=lambda r:r["seconds"])
    print("Fastest measured trial worker count:",best["workers"],flush=True)
    return reports


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days",type=int,default=520)
    parser.add_argument("--workers",type=int,nargs="+",default=[1,4,8,12,16])
    args=parser.parse_args()
    if not 1<=args.days<=1827 or any(not 1<=w<=32 for w in args.workers):
        parser.error("Invalid synthetic benchmark size or workers")
    if args.workers[0]!=1:
        parser.error("Use a one-worker reference first")
    print("Synthetic-only benchmark; logical CPUs:",os.cpu_count(),flush=True)
    with TemporaryDirectory(prefix="goldedge-ohlc-bench-") as directory:
        benchmark(Path(directory),args.days,args.workers)


if __name__=="__main__":
    main()
