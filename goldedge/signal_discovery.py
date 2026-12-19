"""Fixed discovery event study. Read existing verified OHLC caches, no trading."""
import argparse
from collections import defaultdict
from datetime import datetime, UTC
import json
from pathlib import Path
from statistics import mean
import time

from . import ledger
from .continuous_full import digest
from .historical_acquisition import write_json_atomic
from .ohlc_signals import MANIFEST, load_trials, evaluate_trial
from .ohlc_archive import MINUTES
from .ohlc_parallel import worker_results, cached_grids, csv_write
from .ohlc_screen import BLOCKED

PLAN_PATH=ledger.ROOT/"experiments"/"signal-discovery-001.json"
SOURCE_ATTEMPT="a08b4d0b-3af5-47a0-96c5-6ad0f7070607"
SOURCE_REPORT_SHA="0264a9d1b80d58a2699736e0c33ea56d190bec4f4eb0799a8338c31d054c84f5"
HORIZONS=(5,15,30,60,120)
SYMBOLS=("XAUUSD","US100","EURUSD")
START=int(datetime(2015,1,1,tzinfo=UTC).timestamp()*1000)
END=int(datetime(2022,1,1,tzinfo=UTC).timestamp()*1000)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def source_bindings(source):
    report_path=source/"report.json"
    if digest(report_path)!=SOURCE_REPORT_SHA:
        raise ValueError("Original report differs from uploaded frozen report")
    report=read(report_path)
    if report["attempt"]!=SOURCE_ATTEMPT or report["binding"]["manifest_sha256"]!=digest(MANIFEST):
        raise ValueError("Original attempt/manifest differs")
    inputs=source/"inputs.json"
    if digest(inputs)!=report["input_sha256"]:
        raise ValueError("Original input snapshot differs")
    snapshot=read(inputs)
    if set(snapshot["sources"])!=set(SYMBOLS) or snapshot["errors"]:
        raise ValueError("Expected complete original cache inventory")
    for symbol in SYMBOLS:
        b=snapshot["sources"][symbol]
        if b["run_binding"]!=report["binding"]:
            raise ValueError("Original cache identity differs")
        if digest(source/(symbol+"-bars.json"))!=b["bars_sha256"]:
            raise ValueError("Original cache hash differs: "+symbol)
    return snapshot["sources"]


def validate_bars(bars,tf):
    step=MINUTES[tf]*60000
    previous=-1
    for b in bars:
        a,z=b["open_ms"],b["close_ms"]
        if not START<=a<z<=END or z-a!=step or a<=previous or not "2015"<=b["day"][:4]<="2021":
            raise ValueError("Bar clock outside frozen discovery or unordered")
        previous=a
        ready=b["coverage"]=="ready"
        if ready!=all(b[k] is not None for k in ("O","H","L","C")):
            raise ValueError("Invalid cache readiness")


def new_sides(bars,kind):
    """Prior ranges only, 14 scheduled observations, no future input."""
    sides=[0]*len(bars)
    for i,b in enumerate(bars):
        if kind=="body":
            n=1
        elif kind=="three":
            n=3
        else:
            raise ValueError("Unknown new signal")
        start=i-n+1
        if start<14:
            continue
        prior=bars[start-14:start]
        formation=bars[start:i+1]
        if any(x["O"] is None for x in prior+formation):
            continue
        if any(x["day"]!=b["day"] for x in formation):
            continue
        if any(y["open_ms"]!=x["close_ms"] for x,y in zip(formation,formation[1:])):
            continue
        # Reject omitted scheduled bars within a session; normal overnight
        # session boundaries in the original cache are permitted for ranges.
        if any(x["day"]==y["day"] and y["open_ms"]!=x["close_ms"]
               for x,y in zip(prior+formation,(prior+formation)[1:])):
            continue
        scale=mean(x["H"]-x["L"] for x in prior)
        if scale<=0:
            continue
        move=b["C"]-formation[0]["O"]
        side=1 if move>0 else -1
        if abs(move)>=(1.25 if n==1 else 2)*scale and all(
                side*(x["C"]-x["O"])>0 for x in formation):
            sides[i]=side
    return sides


def clock_path(bars,i,steps):
    """Decision at completed bar i; enter i+1, exit i+1+steps."""
    j=i+1+steps
    if j>=len(bars):
        return None
    path=bars[i:j+1]
    if path[-1]["day"]!=path[0]["day"] or any(
            x["day"]!=y["day"] or x["close_ms"]!=y["open_ms"]
            or x["session_bar"]+1!=y["session_bar"] for x,y in zip(path,path[1:])):
        return None
    return j


def observed(bars,i,j):
    if any(b["coverage"]!="ready" for b in bars[i:j+1]):
        return None
    p=bars[i+1]["O"]
    q=bars[j]["O"]
    return p,10000*(q-p)/p


def friction(market,scenario):
    c=market[scenario]
    return (c["spread"]+2*c["slippage"]+
            2*c["commission_usd_lot_side"]/market["usd_per_price_unit_per_lot"]
            +2*market["tick_size"])


def events(bars,sides,steps,market):
    """First clock-eligible event per day, even if its future is unavailable."""
    controls=defaultdict(list)
    chosen={}
    outcomes={}
    for i,b in enumerate(bars):
        j=clock_path(bars,i,steps)
        if j is None or b["coverage"]!="ready":
            continue
        day=b["day"]
        key=(day[:4],b["session_bar"])
        result=observed(bars,i,j)
        if result is not None:
            controls[key].append((day,result[1]))
        side=sides[i]
        if side in (-1,1) and day not in chosen:
            chosen[day]=(i,j,side,key)
            outcomes[day]=result
    rows=[]
    for day,(i,j,side,key) in chosen.items():
        row={"day":day,"direction":side,"signal_open_ms":bars[i]["open_ms"],
             "entry_open_ms":bars[i+1]["open_ms"],"exit_open_ms":bars[j]["open_ms"],
             "status":"missing_future","gross_bps":None,"base_net_bps":None,
             "stress_net_bps":None,"control_bps":None,"excess_bps":None,"controls":0}
        result=outcomes[day]
        if result is not None:
            p,raw=result
            gross=side*raw
            control=[side*v for d,v in controls[key] if d!=day]
            matched=mean(control) if len(control)>=20 else None
            row.update(status="complete",gross_bps=gross,
                       base_net_bps=gross-10000*friction(market,"base")/p,
                       stress_net_bps=gross-10000*friction(market,"stress")/p,
                       controls=len(control),control_bps=matched,
                       excess_bps=gross-matched if matched is not None else None)
        rows.append(row)
    return rows


def metrics(rows):
    complete=[r for r in rows if r["status"]=="complete"]
    matched=[r for r in complete if r["excess_bps"] is not None]
    def avg(field,group):
        return mean(r[field] for r in group) if group else None
    years={}
    for year in map(str,range(2015,2022)):
        group=[r for r in complete if r["day"].startswith(year+"-")]
        years[year]={"n":len(group),"stress_mean_bps":avg("stress_net_bps",group)}
    out={"events":len(rows),"complete":len(complete),"matched":len(matched),
         "availability":len(complete)/len(rows) if rows else 0,
         "matched_share":len(matched)/len(complete) if complete else 0,
         "gross_mean_bps":avg("gross_bps",complete),
         "base_mean_bps":avg("base_net_bps",complete),
         "stress_mean_bps":avg("stress_net_bps",complete),
         "excess_mean_bps":avg("excess_bps",matched),
         "positive_stress_years":sum(y["stress_mean_bps"] is not None and
                                    y["stress_mean_bps"]>0 for y in years.values()),
         "annual":years,
         "long_events":sum(r["direction"]==1 for r in complete),
         "short_events":sum(r["direction"]==-1 for r in complete),
         "gross_hit_rate":sum(r["gross_bps"]>0 for r in complete)/len(complete) if complete else None}
    out["flag"]=(out["complete"]>=100 and out["availability"]>=.95
                 and out["matched_share"]>=.95 and out["base_mean_bps"]>0
                 and out["stress_mean_bps"]>0 and out["excess_mean_bps"]>0
                 and out["positive_stress_years"]>=4)
    return out


def job(args):
    key,spec,symbol,tf,market,source,hash_,output=args
    bars=cached_grids(source/(symbol+"-bars.json"),hash_)[tf]
    validate_bars(bars,tf)
    sides=([x["entry_side"] for x in evaluate_trial(spec,bars)]
           if spec is not None else new_sides(bars,key.split("-")[-1]))
    rows=[]
    artifacts={}
    for h in HORIZONS:
        if h%MINUTES[tf]:
            continue
        events_=events(bars,sides,h//MINUTES[tf],market)
        name=f"{key}-{h}m.csv"
        csv_write(output/name,events_)
        artifacts[name]=digest(output/name)
        rows.append({"signal":key,"instrument":symbol,"timeframe":tf,
                     "horizon_min":h,**metrics(events_)})
    return rows,artifacts


def run(source,output,workers):
    started=time.monotonic()
    bindings=source_bindings(source)
    plan=read(PLAN_PATH)
    trials=load_trials()
    manifest=read(MANIFEST)
    jobs=[]
    for key,s in trials.items():
        if key not in BLOCKED:
            symbol=s["instrument"]
            jobs.append((key,s,symbol,s["timeframe"],s["instrument_spec"],
                         source,bindings[symbol]["bars_sha256"],output))
    for symbol in SYMBOLS:
        for kind in ("body","three"):
            jobs.append((f"SD-{symbol}-{kind}",None,symbol,"M15",manifest["instruments"][symbol],
                         source,bindings[symbol]["bars_sha256"],output))
    expected=sum(sum(h%MINUTES[j[3]]==0 for h in HORIZONS) for j in jobs)
    if len(jobs)!=31:
        raise ValueError("Unexpected fixed signal budget")
    output.mkdir(parents=True,exist_ok=False)
    identity={"source_report_sha256":SOURCE_REPORT_SHA,"source_attempt":SOURCE_ATTEMPT,
              "source_inputs_sha256":digest(source/"inputs.json"),
              "plan_sha256":digest(PLAN_PATH),"manifest_sha256":digest(MANIFEST),
              "code_sha256":ledger.code_hash(),"comparisons":expected}
    ledger.register(plan)
    attempt=ledger.start(plan["id"],identity,once=True)
    try:
        results,artifacts=[],{}
        for rows,files in worker_results(job,jobs,workers,1):
            for name,hsh in files.items():
                if digest(output/name)!=hsh:
                    raise ValueError("Worker artifact differs")
            results.extend(rows)
            artifacts.update(files)
            print(rows[0]["signal"],"completed",len(rows),"horizons",flush=True)
        if len(results)!=expected or len(artifacts)!=expected:
            raise ValueError("Fixed comparison accounting mismatch")
        if ledger.code_hash()!=identity["code_sha256"] or digest(PLAN_PATH)!=identity["plan_sha256"]:
            raise ValueError("Code or plan changed during run")
        if source_bindings(source)!=bindings:
            raise ValueError("Source cache changed during run")
        results.sort(key=lambda r:(not r["flag"],-(r["stress_mean_bps"] or 0),
                                   -(r["excess_mean_bps"] or 0),r["signal"],r["horizon_min"]))
        csv_write(output/"leaderboard.csv",[{k:v for k,v in x.items() if k!="annual"} for x in results])
        report={"attempt":attempt,"identity":identity,"plan":plan,"signal_count":len(jobs),
                "comparison_count":expected,"results":results,
                "flags":[{"signal":x["signal"],"horizon_min":x["horizon_min"]}
                         for x in results if x["flag"]][:5],
                "blocked_original_signals":BLOCKED,"artifacts":artifacts,
                "leaderboard_sha256":digest(output/"leaderboard.csv"),
                "seconds":time.monotonic()-started}
        write_json_atomic(output/"report.json",report)
        ledger.finish(attempt,"completed",{"report_sha256":digest(output/"report.json")})
    except Exception as exc:
        ledger.finish(attempt,"error",{"error":str(exc)})
        raise
    print("Completed",expected,"comparisons; flags",report["flags"],flush=True)
    print("Leaderboard:",output/"leaderboard.csv",flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--workers",type=int,default=12)
    parser.add_argument("--confirm-authorized",action="store_true",required=True)
    a=parser.parse_args()
    if not 1<=a.workers<=32:
        parser.error("Workers must be 1..32")
    run(a.source.resolve(),a.output.resolve(),a.workers)


if __name__=="__main__":
    main()
