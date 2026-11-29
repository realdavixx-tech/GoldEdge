"""Synthetic performance benchmark. No historical data, registry or result access."""
import argparse
import csv
import hashlib
import json
import statistics
import time
from datetime import date,timedelta

from .execution import Quote,check
from .hyp002_core import SCENARIOS,HOLD,day_signals
from .hyp002_runner import ScenarioRun,process_day,metrics
from .hyp_cov002 import decision_times
from .discovery_replay import bounds
from .fast_replay import FastScenarioRun,clear_caches,rounded_price,widened_prices


class HashSink:
    """Hash the exact CSV text, without disk or compression overhead."""
    def __init__(self):
        self.hash=hashlib.sha256()
        self.lines=0
    def write(self,text):
        self.hash.update(text.encode("utf-8"))
        self.lines+=1
        return len(text)


def fixture(days,ticks_per_trade,pattern="repeated"):
    check(type(days) is int and 1<=days<=20,"Days must be 1..20")
    check(type(ticks_per_trade) is int and 10<=ticks_per_trade<=180000,"Ticks must be 10..180000")
    check(pattern in ("repeated","diverse"),"Unknown price pattern")
    origin=date(2019,1,7)
    result=[]
    for offset in range(days):
        d=origin+timedelta(days=offset)
        quotes={}
        for k,dt in enumerate(decision_times(d)):
            t=int(dt.timestamp())*1000
            start=1900.+k*3
            impulse=2. if (k+offset)%2==0 else -2.
            center=start+impulse
            def put(ts,p,spread=.123):
                bid=round(p,3)
                quotes[ts]=Quote(ts,bid,round(bid+spread,3))
            put(t-HOLD-1,start)
            put(t-1,center)
            put(t+250,center)
            put(t+500,center)
            for i in range(ticks_per_trade):
                ts=t+501+i*(HOLD-501)//ticks_per_trade
                if pattern=="repeated":
                    put(ts,center+((i%121)-60)*.013)
                else:
                    # Deterministic non-repeating price/spread combinations.
                    put(ts,center+((i*7919+offset*1009)%100003-50001)*.001,
                        .011+((i*37+offset*17)%401)*.001)
            put(t+HOLD+1000,center+.6)
        result.append((d,[quotes[t] for t in sorted(quotes)]))
    return result


def replay_fixture(dataset,cls):
    sinks={k:HashSink() for k in SCENARIOS}
    runs={k:cls(v,csv.writer(sinks[k])) for k,v in SCENARIOS.items()}
    dates=[]
    signals=[]
    for d,qs in dataset:
        rows=list(day_signals(d,qs))
        signals.extend(rows)
        if d.weekday()<5:
            dates.append(str(d))
        process_day(d,qs,rows,runs)
    end=bounds(dataset[-1][0])[1]-1
    for r in runs.values():
        r.terminal(end)
    return {"decisions":signals,"scenarios":{
        k:{"records":r.records,"issues":r.issues,"counts":dict(r.counts),
           "paths":{a:vars(p) for a,p in r.paths.items()},"metrics":metrics(r,dates),
           "marks_sha256":sinks[k].hash.hexdigest(),"mark_rows":sinks[k].lines}
        for k,r in runs.items()}}


def compare(dataset):
    clear_caches()
    reference=replay_fixture(dataset,ScenarioRun)
    fast=replay_fixture(dataset,FastScenarioRun)
    check(reference==fast,"Synthetic replay equivalence failed")
    return reference


def benchmark(days=3,ticks_per_trade=3000,repeats=3,pattern="repeated"):
    check(type(repeats) is int and 1<=repeats<=5,"Repeats must be 1..5")
    dataset=fixture(days,ticks_per_trade,pattern)
    times={"reference":[],"experimental":[]}
    results=None
    for i in range(repeats):
        outputs={}
        order=(("reference",ScenarioRun),("experimental",FastScenarioRun))
        if i%2:
            order=tuple(reversed(order))
        for name,cls in order:
            clear_caches()
            start=time.perf_counter()
            outputs[name]=replay_fixture(dataset,cls)
            times[name].append(time.perf_counter()-start)
        check(outputs["reference"]==outputs["experimental"],"Synthetic replay equivalence failed")
        results=outputs["reference"]
    median={k:statistics.median(v) for k,v in times.items()}
    return {"status":"synthetic_exact_match","days":days,"pattern":pattern,
            "quotes":sum(len(qs) for _,qs in dataset),"repeats":repeats,
            "active_mark_rows":{k:v["mark_rows"] for k,v in results["scenarios"].items()},
            "seconds":times,"median_seconds":median,
            "speedup":median["reference"]/median["experimental"],
            "limits":"In-memory synthetic fixtures, CSV text hashing; excludes historical loading, disk, gzip, inference and multiworker scheduling. Not end-to-end speed or production qualification."}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--days",type=int,default=3)
    p.add_argument("--ticks-per-trade",type=int,default=3000)
    p.add_argument("--repeats",type=int,default=3)
    p.add_argument("--pattern",choices=("repeated","diverse"),default="repeated")
    a=p.parse_args()
    print(json.dumps(benchmark(a.days,a.ticks_per_trade,a.repeats,a.pattern),indent=2))


if __name__=="__main__":
    main()
