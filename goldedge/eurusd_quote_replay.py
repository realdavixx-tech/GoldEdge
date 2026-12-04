"""Paired historical quote endpoint replay of every frozen EURUSD market state."""
import argparse
from collections import defaultdict
from datetime import datetime, UTC
from hashlib import sha256
from pathlib import Path
from statistics import mean
import math
import time

import numpy as np

from . import ledger
from .continuous_full import DAYS, digest
from .historical_acquisition import write_json_atomic, MARKETS
from .desktop_qualification import pick_records, checked_records
from .ohlc_archive import Archive, WINDOWS, clock_ms, bars_for_window
from .ohlc_parallel import cached_grids, csv_write, worker_results
from .signal_discovery import source_bindings, validate_bars, read, clock_path, observed
from .market_behavior import features, grid_keys, HORIZONS, weekly_test
from .ohlc_signals import MANIFEST

PLAN_PATH=ledger.ROOT/"experiments"/"eurusd-quote-replay-001.json"
BASELINE_ATTEMPT="eb9a03c3-c7a5-4162-bce0-2c4942f49343"
BASELINE_CSV_SHA="c6254f15fc1a8ea978e48d05d0d5616caefc6c6f38a248743b5aadce2192974f"
FAMILY=252
MEAN_SPREAD=0.000014617996604418419
STRESS_SPREAD=0.00010
# Fixed verified commission $5/100,000 units; two adverse slips and rounding.
BASE_EXTRA=0.00011
STRESS_EXTRA=0.00015


def quotes(archive,start,end):
    times,bids,asks=[],[],[]
    divisor=MARKETS["EURUSD"]["price_divisor"]
    for h in range(start//3600000,(end-1)//3600000+1):
        dt=datetime.fromtimestamp(h*3600,UTC)
        key=(dt.date().isoformat(),dt.hour)
        if key not in archive.hours or key in archive.missing:
            continue
        row=archive.hours[key]
        raw,_=pick_records(archive.source,row)
        if raw is None:
            raise ValueError("Verified hour missing: "+row["id"])
        data=checked_records(raw,row)
        archive.source_hash.update(row["id"].encode()+b"\0"+sha256(raw).digest())
        t=data["ms"].astype(np.int64)+h*3600000
        valid=(t>=start)&(t<end)&(data["ask"]>data["bid"])
        times.append(t[valid])
        bids.append(data["bid"][valid].astype(np.int64))
        asks.append(data["ask"][valid].astype(np.int64))
    if not times:
        return np.empty(0,dtype=np.int64),np.empty(0,dtype=np.int64),np.empty(0,dtype=np.int64)
    t,b,a=map(np.concatenate,(times,bids,asks))
    if np.any(t[1:]<t[:-1]):
        raise ValueError("Unordered quotes")
    return t,b,a


def reconstruct(day,start,end,t,b,a,divisor):
    mid=(b+a)/(2*divisor)
    bars=bars_for_window(day,start,end,15,t,mid)
    endpoints={}
    for bar in bars:
        if bar["coverage"]=="ready":
            i=int(np.searchsorted(t,bar["open_ms"]))
            if int(t[i])!=bar["first_ms"]:
                raise ValueError("Endpoint clock differs")
            endpoints[bar["open_ms"]]=(float(b[i]/divisor),float(a[i]/divisor),int(t[i]))
    return bars,endpoints


def year_job(args):
    local,year,expected,expected_hash=args
    archive=Archive(local,"EURUSD")
    zone,hour,minute,length=WINDOWS["EURUSD"]
    by_day=defaultdict(list)
    for row in expected:
        by_day[row["day"]].append(row)
    endpoints={}
    days_seen=set()
    for day in DAYS:
        if day.year!=year or day.weekday()>=5:
            continue
        start=clock_ms(day,zone,hour,minute)
        end=start+length*60000
        t,b,a=quotes(archive,start,end)
        bars,points=reconstruct(day,start,end,t,b,a,MARKETS["EURUSD"]["price_divisor"])
        if bars!=by_day.get(str(day)):
            raise ValueError("Frozen M15 reconstruction differs: "+str(day))
        endpoints.update(points)
        days_seen.add(str(day))
    if days_seen!=set(by_day) or archive.source_hash.hexdigest()!=expected_hash:
        raise ValueError("Original calendar/source hash differs: "+str(year))
    return year,endpoints


def returns(side,entry,exit_,p):
    b0,a0,_=entry
    b1,a1,_=exit_
    gross=side*((b1+a1-b0-a0)/2)
    raw=(b1-a0) if side==1 else (b0-a1)
    spread=((a0-b0)+(a1-b1))/2
    if not math.isclose(raw,gross-spread,abs_tol=1e-8):
        raise ValueError("Bid/ask arithmetic mismatch")
    scale=10000/p
    return {"gross":gross*scale,"observed_spread_price":spread,
            "historical_base":(raw-BASE_EXTRA)*scale,
            "historical_stress":(gross-2*spread-STRESS_EXTRA)*scale,
            "overlay_base":(gross-MEAN_SPREAD-BASE_EXTRA)*scale,
            "overlay_stress":(gross-STRESS_SPREAD-STRESS_EXTRA)*scale}


def scenario(rows,prefix,availability,matched_share,excess):
    base=[x[prefix+"_base"] for x in rows]
    stress=[x[prefix+"_stress"] for x in rows]
    n=len(rows)
    annual={}
    for year in map(str,range(2015,2022)):
        values=[x[prefix+"_stress"] for x in rows if x["day"].startswith(year+"-")]
        annual[year]={"n":len(values),"mean":mean(values) if values else None,"total":sum(values)}
    best=max(annual.values(),key=lambda x:x["total"])
    remainder=n-best["n"]
    leave=(sum(stress)-best["total"])/remainder if remainder else None
    years=sum(x["n"]>=10 and x["mean"]>0 for x in annual.values())
    weeks,se,p=weekly_test([(x["day"],x[prefix+"_stress"]) for x in rows])
    b=mean(base) if n else None
    s=mean(stress) if n else None
    flag=(n>=100 and weeks>=40 and availability>=.95 and matched_share>=.95
          and b>0 and s>0 and excess is not None and excess>0
          and years>=4 and leave is not None and leave>0)
    adjusted=min(1.,p*2*FAMILY)
    return {"base_mean_bps":b,"stress_mean_bps":s,"positive_years":years,
            "leave_best_year_stress_bps":leave,"weeks":weeks,"weekly_se_bps":se,
            "p_approx":p,"p_bonferroni":adjusted,"economic_flag":flag,
            "corrected_flag":flag and adjusted<=.05,"annual":annual}


def replay(bars,endpoints,original):
    states=features(bars)
    groups=defaultdict(list)
    for i,state in enumerate(states):
        if state is None:
            continue
        for h in HORIZONS:
            j=clock_path(bars,i,h//15)
            if j is None:
                continue
            key=(h,bars[i]["session_bar"],*state)
            outcome=observed(bars,i,j)
            if outcome is None:
                groups[key].append(None)
                continue
            p,raw=outcome
            e=endpoints[bars[i+1]["open_ms"]]
            x=endpoints[bars[j]["open_ms"]]
            if not math.isclose((e[0]+e[1])/2,p,abs_tol=1e-9,rel_tol=0):
                raise ValueError("Entry midpoint mismatch")
            groups[key].append((bars[i]["day"],p,raw,e,x))
    result=[]
    for h,slot,direction,vol in grid_keys("EURUSD"):
        events=groups[h,slot,direction,vol]
        for side in (-1,1):
            ident=f"EURUSD-{slot:02}-{direction}-{vol}-{side:+d}-{h}"
            prior=original[ident]
            rows=[]
            for event in events:
                if event is None:
                    continue
                day,p,raw,e,x=event
                row={"day":day,**returns(side,e,x,p)}
                if not math.isclose(row["gross"],side*raw,abs_tol=1e-7,rel_tol=0):
                    raise ValueError("Gross return parity failed: "+ident)
                rows.append(row)
            n=len(rows)
            gross=mean(x["gross"] for x in rows) if n else None
            if (n!=prior["complete"] or len(events)!=prior["events"]
                or (n and not math.isclose(gross,prior["gross_mean_bps"],abs_tol=1e-7,rel_tol=0))):
                raise ValueError("Original cohort differs: "+ident)
            row={k:prior[k] for k in ("id","instrument","session_bar","direction_state",
                "volatility","side","horizon_min","events","complete","availability",
                "matched_share","excess_mean_bps")}
            row.update(gross_mean_bps=gross,original_base_mean_bps=prior["base_mean_bps"],
                       original_stress_mean_bps=prior["stress_mean_bps"],
                       observed_mean_spread_price=mean(x["observed_spread_price"] for x in rows) if n else None)
            for label in ("historical","overlay"):
                row[label]=scenario(rows,label,row["availability"],row["matched_share"],row["excess_mean_bps"])
            result.append(row)
    return result


def flat(row):
    out={k:v for k,v in row.items() if k not in ("historical","overlay")}
    for label in ("historical","overlay"):
        out.update({label+"_"+k:v for k,v in row[label].items() if k!="annual"})
    return out


def run(local,source,baseline,output,workers):
    started=time.monotonic()
    bindings=source_bindings(source)
    if digest(baseline/"leaderboard.csv")!=BASELINE_CSV_SHA:
        raise ValueError("Original market behavior leaderboard differs")
    baseline_hash=digest(baseline/"report.json")
    report=read(baseline/"report.json")
    if (report["attempt"]!=BASELINE_ATTEMPT or report["leaderboard_sha256"]!=BASELINE_CSV_SHA
        or report["identity"]["source_inputs_sha256"]!=digest(source/"inputs.json")
        or report["identity"]["source_report_sha256"]!=digest(source/"report.json")):
        raise ValueError("Original market behavior report identity differs")
    # Bind report to exact known leaderboard, including all numeric columns.
    import csv
    with (baseline/"leaderboard.csv").open(encoding="utf-8",newline="") as f:
        csv_rows={x["id"]:x for x in csv.DictReader(f)}
    original={x["id"]:x for x in report["results"] if x["instrument"]=="EURUSD"}
    if len(original)!=FAMILY or len(csv_rows)!=1872:
        raise ValueError("Unexpected baseline family")
    for ident,row in original.items():
        for key,value in row.items():
            if key=="annual":
                continue
            if csv_rows[ident][key]!=("" if value is None else str(value)):
                raise ValueError("Report/leaderboard mismatch: "+ident+" "+key)
    b=bindings["EURUSD"]
    bars=cached_grids(source/"EURUSD-bars.json",b["bars_sha256"])["M15"]
    validate_bars(bars,"M15")
    jobs=[(local,y,[x for x in bars if x["day"].startswith(str(y)+"-")],
           b["year_source_sha256"][str(y)]) for y in range(2015,2022)]
    if not ledger.DB.is_file():
        raise FileNotFoundError("Central registry missing")
    output.mkdir(parents=True,exist_ok=False)
    plan=read(PLAN_PATH)
    identity={"baseline_report_sha256":baseline_hash,"baseline_csv_sha256":BASELINE_CSV_SHA,
              "source_inputs_sha256":digest(source/"inputs.json"),
              "plan_sha256":digest(PLAN_PATH),"code_sha256":ledger.code_hash(),
              "comparisons":FAMILY}
    ledger.register(plan)
    attempt=ledger.start(plan["id"],identity,once=True)
    try:
        endpoints={}
        for year,points in worker_results(year_job,jobs,workers,1):
            if set(points)&set(endpoints):
                raise ValueError("Duplicate endpoint")
            endpoints.update(points)
            print(year,"verified archive endpoints",len(points),flush=True)
        if len(endpoints)!=sum(x["coverage"]=="ready" for x in bars):
            raise ValueError("Endpoint coverage mismatch")
        results=replay(bars,endpoints,original)
        if len(results)!=FAMILY or len({x["id"] for x in results})!=FAMILY:
            raise ValueError("Family accounting mismatch")
        if (ledger.code_hash()!=identity["code_sha256"] or digest(PLAN_PATH)!=identity["plan_sha256"]
            or source_bindings(source)!=bindings or digest(baseline/"report.json")!=baseline_hash
            or digest(baseline/"leaderboard.csv")!=BASELINE_CSV_SHA):
            raise ValueError("Run identity changed")
        results.sort(key=lambda x:(not x["historical"]["economic_flag"],
            x["historical"]["p_bonferroni"],
            -(x["historical"]["stress_mean_bps"] if x["complete"] else -1e99),x["id"]))
        csv_write(output/"leaderboard.csv",[flat(x) for x in results])
        counts={}
        for label in ("historical","overlay"):
            counts[label]={k:sum(bool(x[label][k]) if k.endswith("flag") else
                              x[label][k] is not None and x[label][k]>0 for x in results)
                           for k in ("base_mean_bps","stress_mean_bps","economic_flag","corrected_flag")}
        final={"attempt":attempt,"identity":identity,"plan":plan,"counts":counts,
               "candidates":[x["id"] for x in results if x["historical"]["economic_flag"]][:5],
               "results":results,"seconds":time.monotonic()-started,
               "leaderboard_sha256":digest(output/"leaderboard.csv")}
        write_json_atomic(output/"report.json",final)
        ledger.finish(attempt,"completed",{"report_sha256":digest(output/"report.json")})
    except Exception as exc:
        ledger.finish(attempt,"error",{"error":str(exc)})
        raise
    print("Completed",FAMILY,"comparisons",counts,"candidates",final["candidates"],flush=True)
    print("Leaderboard:",output/"leaderboard.csv",flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("local","source","baseline","output"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--workers",type=int,default=7)
    parser.add_argument("--confirm-authorized",action="store_true",required=True)
    a=parser.parse_args()
    if not 1<=a.workers<=7:
        parser.error("Use 1..7 year workers")
    run(a.local.resolve(),a.source.resolve(),a.baseline.resolve(),a.output.resolve(),a.workers)


if __name__=="__main__":
    main()
