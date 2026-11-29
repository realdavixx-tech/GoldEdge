"""Synthetic-only benchmark, no historical data or registry."""
import argparse
import csv
import gzip
import hashlib
import json
import statistics
import tempfile
import time
from contextlib import ExitStack
from datetime import date,timedelta
from pathlib import Path
from .execution import Quote,check
from .fast_replay import clear_caches
from .hyp004_core import RangeSignal,ARMS,SCENARIOS
from .hyp004_runner import BreakoutRun,replay_day,summarize
from .fast_breakout import FastBreakoutRun
from .discovery_replay import bounds


def fixture(days,ticks,pattern):
    check(1<=days<=28 and 10<=ticks<=180000,"Invalid synthetic workload")
    check(pattern in ("repeated","diverse"),"Invalid pattern")
    out=[]
    for i in range(days):
        d=date(2019,1,7)+timedelta(days=i)
        s=RangeSignal(d)
        qs=[]
        if d.weekday()<5:
            for j,t in enumerate(range(s.start,s.end,1000)):
                p=1900.+j%2
                qs.append(Quote(t,p,p+.02))
            p=1902. if i%2==0 else 1899.
            qs.append(Quote(s.end,p,p+.02))
            qs.extend([Quote(s.end+250,p,p+.02),Quote(s.end+500,p,p+.02)])
            for j in range(ticks):
                t=s.end+1000+j*(s.noon-s.end-2000)//ticks
                v=p+(j%31)*.001 if pattern=="repeated" else p+j*.000123
                qs.append(Quote(t,v,v+.02+(j%17)*.001))
            qs.extend([Quote(s.noon+250,p+1,p+1.02),Quote(s.noon+500,p+1,p+1.02)])
        for q in qs:
            if q.ts>=s.cutoff:
                break
            s.step(q)
        out.append((d,qs,s.terminal(s.cutoff) if d.weekday()<5 else None))
    return out


def replay(data,cls,folder):
    folder.mkdir()
    runs={k:cls(v) for k,v in SCENARIOS.items()}
    with ExitStack() as stack:
        for k,r in runs.items():
            f=stack.enter_context(gzip.open(folder/(k+".gz"),"wt",encoding="utf-8",newline="",compresslevel=1))
            r.mark_writer=csv.writer(f)
            r.mark_writer.writerow(["quote_ms","decision_ms",*ARMS])
        for d,qs,row in data:
            replay_day(d,qs,row,runs)
        for r in runs.values():
            r.terminal(bounds(data[-1][0])[1]-1)
    dates=[str(d) for d,_,_ in data if d.weekday()<5]
    result={}
    for k,r in runs.items():
        h=hashlib.sha256()
        with gzip.open(folder/(k+".gz"),"rb") as f:
            for block in iter(lambda:f.read(1024*1024),b""):
                h.update(block)
        result[k]={"records":r.records,"issues":r.issues,"counts":dict(r.counts),
                   "paths":{a:vars(p) for a,p in r.paths.items()},
                   "summary":summarize(r,dates),"marks_sha256":h.hexdigest()}
    return result


def benchmark(days=5,ticks=10000,pattern="diverse",repeats=3):
    check(1<=repeats<=5,"Invalid repeats")
    data=fixture(days,ticks,pattern)
    engines=(("reference",BreakoutRun),("shared",FastBreakoutRun))
    times={k:[] for k,_ in engines}
    expected=None
    with tempfile.TemporaryDirectory(prefix="goldedge-breakout-") as tmp:
        for i in range(repeats):
            for k,cls in engines if i%2==0 else reversed(engines):
                clear_caches()
                start=time.perf_counter()
                result=replay(data,cls,Path(tmp)/f"{i}-{k}")
                times[k].append(time.perf_counter()-start)
                if expected is None:
                    expected=result
                check(result==expected,"Exact breakout replay mismatch")
    med={k:statistics.median(v) for k,v in times.items()}
    return {"status":"synthetic_exact_match","quotes":sum(len(q) for _,q,_ in data),
            "days":days,"pattern":pattern,"repeats":repeats,"seconds":times,
            "median_seconds":med,"speedup":med["reference"]/med["shared"],
            "limits":"Synthetic only; gzip, hash and summaries included; no historical loading or inference."}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--days",type=int,default=5)
    p.add_argument("--ticks-per-trade",type=int,default=10000)
    p.add_argument("--pattern",choices=("repeated","diverse"),default="diverse")
    p.add_argument("--repeats",type=int,default=3)
    a=p.parse_args()
    print(json.dumps(benchmark(a.days,a.ticks_per_trade,a.pattern,a.repeats),indent=2))


if __name__=="__main__":
    main()
