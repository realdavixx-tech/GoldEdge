"""Fixed M15 market-state scan; no broker or reserved data access."""
import argparse
from collections import defaultdict, deque
from datetime import date
import math
from pathlib import Path
from statistics import mean
import time

from . import ledger
from .continuous_full import digest
from .historical_acquisition import write_json_atomic
from .ohlc_parallel import cached_grids, csv_write, worker_results
from .ohlc_signals import MANIFEST
from .signal_discovery import (read, source_bindings, validate_bars, friction,
                               clock_path, observed, SOURCE_REPORT_SHA)

PLAN_PATH=ledger.ROOT/"experiments"/"market-behavior-001.json"
SLOTS={"XAUUSD":12,"US100":24,"EURUSD":10}
HORIZONS=(15,30,60,120)
DIRECTIONS=("bearish","neutral","bullish")
VOLATILITY=("low","middle","high")
FAMILY=1872


def features(bars):
    """Use only the last three completed bars and earlier-day clock history."""
    history=defaultdict(lambda:deque(maxlen=60))
    out=[None]*len(bars)
    for i in range(2,len(bars)):
        path=bars[i-2:i+1]
        b=path[-1]
        if any(x["day"]!=b["day"] or x["coverage"]!="ready" for x in path):
            continue
        if any(x["close_ms"]!=y["open_ms"] or x["session_bar"]+1!=y["session_bar"]
               for x,y in zip(path,path[1:])):
            continue
        span=sum(x["H"]-x["L"] for x in path)
        if span<=0 or path[0]["O"]<=0:
            continue
        ratio=(b["C"]-path[0]["O"])/span
        vol=span/path[0]["O"]
        direction="bearish" if ratio<-.25 else "bullish" if ratio>.25 else "neutral"
        h=history[b["session_bar"]]
        if len(h)==60:
            ranks=sorted(h)
            regime="low" if vol<=ranks[19] else "high" if vol>ranks[39] else "middle"
            out[i]=(direction,regime)
        h.append(vol)
    return out


def grid_keys(symbol):
    for horizon in HORIZONS:
        for slot in range(3,SLOTS[symbol]-horizon//15):
            for direction in DIRECTIONS:
                for vol in VOLATILITY:
                    yield horizon,slot,direction,vol


def week_key(day):
    y,w,_=date.fromisoformat(day).isocalendar()
    return y,w


def weekly_test(rows):
    """Approximate clustered mean test; weeks may still be dependent."""
    if not rows:
        return 0,None,1.
    avg=mean(v for _,v in rows)
    sums=defaultdict(float)
    for day,v in rows:
        sums[week_key(day)]+=v-avg
    g=len(sums)
    if len(rows)<100 or g<40:
        return g,None,1.
    se=math.sqrt(g/(g-1)*sum(v*v for v in sums.values()))/len(rows)
    if se<=0:
        return g,se,1.
    return g,se,.5*math.erfc(avg/se/math.sqrt(2))


def score(symbol,key,side,events,controls,market):
    horizon,slot,direction,vol=key
    complete=[]
    for day,outcome in events:
        if outcome is None:
            continue
        p,raw=outcome
        gross=side*raw
        base=gross-10000*friction(market,"base")/p
        stress=gross-10000*friction(market,"stress")/p
        n,total=controls.get(day[:4],(0,0.))
        excess=gross-side*total/n if n>=20 else None
        complete.append((day,gross,base,stress,excess))
    n=len(complete)
    matched=[x[4] for x in complete if x[4] is not None]
    annual={}
    for year in map(str,range(2015,2022)):
        values=[x[3] for x in complete if x[0].startswith(year+"-")]
        annual[year]={"n":len(values),"mean":mean(values) if values else None,
                      "total":sum(values)}
    weeks,se,p=weekly_test([(x[0],x[3]) for x in complete])
    adjusted=min(1.,p*FAMILY)
    total=sum(x[3] for x in complete)
    best=max(annual.values(),key=lambda x:x["total"])
    remainder=n-best["n"]
    leave_best=(total-best["total"])/remainder if remainder else None
    r={"id":f"{symbol}-{slot:02}-{direction}-{vol}-{side:+d}-{horizon}",
       "instrument":symbol,"session_bar":slot,"direction_state":direction,
       "volatility":vol,"side":side,"horizon_min":horizon,
       "events":len(events),"complete":n,"weeks":weeks,
       "availability":n/len(events) if events else 0.,
       "matched_share":len(matched)/n if n else 0.,
       "gross_mean_bps":mean(x[1] for x in complete) if n else None,
       "base_mean_bps":mean(x[2] for x in complete) if n else None,
       "stress_mean_bps":mean(x[3] for x in complete) if n else None,
       "excess_mean_bps":mean(matched) if matched else None,
       "positive_years":sum(x["n"]>=10 and x["mean"]>0 for x in annual.values()),
       "leave_best_year_stress_bps":leave_best,"weekly_se_bps":se,
       "p_approx":p,"p_bonferroni":adjusted,"annual":annual}
    r["economic_flag"]=(n>=100 and weeks>=40 and r["availability"]>=.95
        and r["matched_share"]>=.95 and r["base_mean_bps"]>0
        and r["stress_mean_bps"]>0 and r["excess_mean_bps"]>0
        and r["positive_years"]>=4 and leave_best is not None and leave_best>0)
    r["corrected_flag"]=r["economic_flag"] and adjusted<=.05
    return r


def scan(symbol,bars,market):
    validate_bars(bars,"M15")
    states=features(bars)
    groups=defaultdict(list)
    totals=defaultdict(lambda:[0,0.])
    subtotals=defaultdict(lambda:[0,0.])
    for i,state in enumerate(states):
        if state is None:
            continue
        b=bars[i]
        slot=b["session_bar"]
        if not 3<=slot<=SLOTS[symbol]:
            raise ValueError("Unexpected session clock")
        year=b["day"][:4]
        for horizon in HORIZONS:
            j=clock_path(bars,i,horizon//15)
            if j is None:
                continue
            key=(horizon,slot,*state)
            outcome=observed(bars,i,j)
            groups[key].append((b["day"],outcome))
            if outcome is not None:
                for bucket in (totals[horizon,slot,year],subtotals[key,year]):
                    bucket[0]+=1
                    bucket[1]+=outcome[1]
    result=[]
    keys=list(grid_keys(symbol))
    if set(groups)-set(keys):
        raise ValueError("Event outside fixed grid")
    for key in keys:
        horizon,slot,*_=key
        control={}
        for year in map(str,range(2015,2022)):
            n,s=totals[horizon,slot,year]
            a,b=subtotals[key,year]
            control[year]=(n-a,s-b)
        for side in (-1,1):
            result.append(score(symbol,key,side,groups[key],control,market))
    return result


def job(args):
    symbol,source,hsh,market=args
    bars=cached_grids(source/(symbol+"-bars.json"),hsh)["M15"]
    return symbol,scan(symbol,bars,market)


def run(source,output,workers):
    started=time.monotonic()
    bindings=source_bindings(source)
    plan=read(PLAN_PATH)
    markets=read(MANIFEST)["instruments"]
    jobs=[(s,source,bindings[s]["bars_sha256"],markets[s]) for s in SLOTS]
    if sum(2*len(list(grid_keys(s))) for s in SLOTS)!=FAMILY:
        raise ValueError("Fixed family size mismatch")
    if not ledger.DB.is_file():
        raise FileNotFoundError("Central registry missing")
    output.mkdir(parents=True,exist_ok=False)
    identity={"source_report_sha256":SOURCE_REPORT_SHA,
              "source_inputs_sha256":digest(source/"inputs.json"),
              "plan_sha256":digest(PLAN_PATH),"manifest_sha256":digest(MANIFEST),
              "code_sha256":ledger.code_hash(),"comparisons":FAMILY}
    ledger.register(plan)
    attempt=ledger.start(plan["id"],identity,once=True)
    try:
        results=[]
        for symbol,rows in worker_results(job,jobs,workers,1):
            print(symbol,"completed",len(rows),"comparisons",flush=True)
            results.extend(rows)
        if len(results)!=FAMILY or len({x["id"] for x in results})!=FAMILY:
            raise ValueError("Comparison accounting mismatch")
        if (ledger.code_hash()!=identity["code_sha256"]
            or digest(PLAN_PATH)!=identity["plan_sha256"]
            or source_bindings(source)!=bindings):
            raise ValueError("Run identity changed")
        results.sort(key=lambda x:(not x["economic_flag"],x["p_bonferroni"],
                                    -(x["stress_mean_bps"] if x["stress_mean_bps"] is not None else -1e99),
                                    x["id"]))
        csv_write(output/"leaderboard.csv",[{k:v for k,v in x.items() if k!="annual"}
                                           for x in results])
        report={"attempt":attempt,"plan":plan,"identity":identity,
                "comparisons":FAMILY,"economic_count":sum(x["economic_flag"] for x in results),
                "corrected_count":sum(x["corrected_flag"] for x in results),
                "candidates":[x["id"] for x in results if x["economic_flag"]][:5],
                "results":results,"seconds":time.monotonic()-started,
                "leaderboard_sha256":digest(output/"leaderboard.csv")}
        write_json_atomic(output/"report.json",report)
        ledger.finish(attempt,"completed",{"report_sha256":digest(output/"report.json")})
    except Exception as exc:
        ledger.finish(attempt,"error",{"error":str(exc)})
        raise
    print("Completed",FAMILY,"comparisons; economic",report["economic_count"],
          "corrected",report["corrected_count"],"candidates",report["candidates"],flush=True)
    print("Leaderboard:",output/"leaderboard.csv",flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--workers",type=int,default=3)
    parser.add_argument("--confirm-authorized",action="store_true",required=True)
    a=parser.parse_args()
    if not 1<=a.workers<=3:
        parser.error("Use 1..3 independent instrument workers")
    run(a.source.resolve(),a.output.resolve(),a.workers)


if __name__=="__main__":
    main()
