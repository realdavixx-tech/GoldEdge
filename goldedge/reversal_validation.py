"""Two frozen reversal candidates; 2022–2023 only, separate from discovery."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, UTC
from hashlib import sha256
import lzma
import math
from pathlib import Path
from statistics import mean

import numpy as np

from . import ledger, historical_acquisition as a
from .continuous_full import digest
from .desktop_qualification import checked_records
from .ohlc_archive import clock_ms
from .ohlc_parallel import cached_grids, csv_write
from .signal_discovery import source_bindings, read, clock_path, observed
from .market_behavior import features, week_key
from . import eurusd_quote_replay as fx, us100_quote_replay as ix

PLAN=ledger.ROOT/"experiments"/"reversal-validation-2022-23.json"
START=date(2022,1,1)
END=date(2024,1,1)
SPECS={
    "EURUSD":("Europe/London",7,0,90,0,3,"bullish","middle",-1,2,fx),
    "US100":("America/New_York",13,15,120,15,18,"bearish","high",1,4,ix),
}
EXCLUDED=set("2022-01-17 2022-02-21 2022-04-15 2022-05-30 2022-06-20 2022-07-04 2022-09-05 2022-11-24 2022-11-25 2022-12-26 2023-01-02 2023-01-16 2023-02-20 2023-04-07 2023-05-29 2023-06-19 2023-07-03 2023-07-04 2023-09-04 2023-11-23 2023-11-24 2023-12-25".split())


def windows(symbol):
    zone,h,m,length,*_=SPECS[symbol]
    for offset in range((END-START).days):
        day=START+timedelta(days=offset)
        if day.weekday()>=5 or symbol=="US100" and str(day) in EXCLUDED:
            continue
        start=clock_ms(day,zone,h,m)
        yield day,start,start+length*60000


def interval(symbol,h):
    dt=datetime.fromtimestamp(h*3600,UTC)
    if symbol not in SPECS or not START<=dt.date()<END:
        raise ValueError("Outside authorized validation partition")
    feed=a.MARKETS[symbol]["feed"]
    return {"id":f"{feed}|{dt.date()}|{dt.hour:02}","symbol":symbol,
            "feed":feed,"date":str(dt.date()),"hour_utc":dt.hour,
            "url":f"{a.BI5_ENDPOINT}/{feed}/{dt.year}/{dt.month-1:02}/{dt.day:02}/{dt.hour:02}h_ticks.bi5"}


def schedule():
    return [interval(s,h) for s in SPECS for _,start,end in windows(s)
            for h in range(start//3600000,(end-1)//3600000+1)]


def existing(local,root,row):
    """Read verified existing files without modifying old caches."""
    key="fx-london" if row["symbol"]=="EURUSD" else "us100"
    old=local/"historical-acquisition"/key
    for directory in (root,old):
        for getter,native in ((a.raw_paths,False),(a.jforex_source_paths,True)):
            path,meta=getter(directory,row)
            if not (path.is_file() and meta.is_file()):
                continue
            info=read(meta)
            if info.get("status") not in ("downloaded","recovered"):
                continue
            if native and (info.get("interval")!=row["id"] or
                           info.get("source_format")!="jforex_native_tick_records"):
                raise ValueError("Invalid native identity")
            if not native and info.get("url")!=row["url"]:
                raise ValueError("Invalid BI5 identity")
            data=path.read_bytes()
            if len(data)!=info.get("bytes") or sha256(data).hexdigest()!=info.get("sha256"):
                raise ValueError("Existing source integrity error: "+str(path))
            raw=data if native else lzma.decompress(data)
            checked_records(raw,row)
            return raw
    for stage_root in (root/"desktop-exports",local/"historical-acquisition"/"desktop-fast"/"exports"):
        stage=stage_root/row["symbol"]/row["date"]/f"{row['hour_utc']:02}.ticks"
        if stage.is_file() != stage.with_suffix(".sha256").is_file():
            raise ValueError("Incomplete desktop export: "+str(stage))
        if stage.is_file():
            raw=stage.read_bytes()
            if sha256(raw).hexdigest()!=stage.with_suffix(".sha256").read_text(encoding="ascii").strip():
                raise ValueError("Desktop export hash differs")
            checked_records(raw,row)
            return raw
    return None


def acquire(local,root,workers):
    rows=schedule()
    controller=a.AdaptiveRequestController(worker_cap=workers,cooldown_path=root/"cooldown.json")
    transport=a.PersistentHTTPTransport()
    def task(row):
        raw=existing(local,root,row)
        if raw is not None:
            return row["symbol"],"cached"
        data,meta=a.obtain_interval(row,root,controller=controller,transport=transport,attempts=4)
        return row["symbol"],meta["status"]
    counts=Counter()
    # Bounded batches avoid queueing thousands of requests on provider restriction.
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for i in range(0,len(rows),workers):
            for result in pool.map(task,rows[i:i+workers]):
                counts[result]+=1
            if i//workers%20==0 or i+workers>=len(rows):
                print("Acquisition",sum(counts.values()),"/",len(rows),flush=True)
    return {f"{s}/{status}":n for (s,status),n in counts.items()}


def load_symbol(local,root,symbol):
    zone,h,m,length,shift,slot,d,v,side,steps,module=SPECS[symbol]
    divisor=a.MARKETS[symbol]["price_divisor"]
    bars=[]
    endpoints={}
    source={}
    for day,start,end in windows(symbol):
        arrays=[]
        for hour in range(start//3600000,(end-1)//3600000+1):
            row=interval(symbol,hour)
            raw=existing(local,root,row)
            source[row["id"]]=sha256(raw).hexdigest() if raw is not None else None
            if raw is None:
                continue
            values=checked_records(raw,row)
            t=values["ms"].astype(np.int64)+hour*3600000
            valid=(t>=start)&(t<end)&(values["ask"]>values["bid"])
            arrays.append((t[valid],values["bid"][valid].astype(np.int64),values["ask"][valid].astype(np.int64)))
        t,b,ask=tuple(np.concatenate(x) for x in zip(*arrays)) if arrays else tuple(np.empty(0,dtype=np.int64) for _ in range(3))
        if np.any(t[1:]<t[:-1]):
            raise ValueError("Unordered source")
        daybars,points=module.reconstruct(day,start,end,t,b,ask,divisor)
        for bar in daybars:
            bar["session_bar"]+=shift
        bars.extend(daybars)
        endpoints.update(points)
    return bars,endpoints,source


def prepared(local,root,source,symbol,binding):
    bars,endpoints,hashes=load_symbol(local,root,symbol)
    prior=cached_grids(source/(symbol+"-bars.json"),binding["bars_sha256"])["M15"]
    combined=prior+bars
    states=features(combined)
    _,_,_,_,_,slot,_,_,_,steps,_=SPECS[symbol]
    counts=defaultdict(Counter)
    for i in range(len(prior),len(combined)):
        bar=combined[i]
        if bar["session_bar"]!=slot:
            continue
        c=counts[bar["day"][:4]]
        c["scheduled"]+=1
        c["feature_ready"]+=states[i] is not None
        j=clock_path(combined,i,steps)
        c["path_ready"]+=j is not None and all(x["coverage"]=="ready" for x in combined[i-2:j+1])
    summary={}
    for year in ("2022","2023"):
        c=counts[year]
        n=c["scheduled"]
        summary[year]={**c,"feature_fraction":c["feature_ready"]/n if n else 0,
                       "path_fraction":c["path_ready"]/n if n else 0}
    return combined,states,len(prior),endpoints,hashes,summary


def qualified(summary):
    return all(x["feature_fraction"]>=.95 and x["path_fraction"]>=.95 for x in summary.values())


def inference(rows,field):
    vals=[r[field] for r in rows]
    if not vals:
        return {"mean":None,"se":None,"ci95":None,"p_approx":None,"p_bonferroni":None}
    avg=mean(vals)
    sums=defaultdict(float)
    for r in rows:
        sums[week_key(r["day"])]+=r[field]-avg
    g=len(sums)
    se=math.sqrt(g/(g-1)*sum(v*v for v in sums.values()))/len(vals) if g>=10 else None
    p=.5*math.erfc(avg/se/math.sqrt(2)) if se else None
    return {"mean":avg,"weeks":g,"se":se,"ci95":[avg-1.96*se,avg+1.96*se] if se is not None else None,
            "p_approx":p,"p_bonferroni":min(1,p*4) if p is not None else None}


def evaluate(symbol,prepared_data):
    bars,states,offset,points,hashes,summary=prepared_data
    _,_,_,_,_,slot,d,v,side,steps,module=SPECS[symbol]
    rows=[]
    control=defaultdict(list)
    for i in range(offset,len(bars)):
        if bars[i]["session_bar"]!=slot or states[i] is None:
            continue
        j=clock_path(bars,i,steps)
        if j is None:
            raise ValueError("Unexpected validation clock")
        day=bars[i]["day"]
        outcome=observed(bars,i,j)
        if states[i]!=(d,v):
            if outcome is not None:
                control[day[:4]].append(side*outcome[1])
            continue
        row={"day":day,"status":"missing_future","entry_open_ms":bars[i+1]["open_ms"],
             "exit_open_ms":bars[j]["open_ms"]}
        if outcome is not None:
            p,raw=outcome
            result=module.returns(side,points[bars[i+1]["open_ms"]],points[bars[j]["open_ms"]],p)
            if not math.isclose(result["gross"],side*raw,abs_tol=1e-7,rel_tol=0):
                raise ValueError("Gross parity failed")
            row.update(status="complete",**result)
        rows.append(row)
    complete=[r for r in rows if r["status"]=="complete"]
    for row in complete:
        peers=control[row["day"][:4]]
        row["excess_bps"]=row["gross"]-mean(peers) if len(peers)>=20 else None
    matched=[r["excess_bps"] for r in complete if r["excess_bps"] is not None]
    fields=("gross","historical_base","historical_stress","overlay_base","overlay_stress")
    averages={f:mean(r[f] for r in complete) if complete else None for f in fields}
    annual={}
    for year in ("2022","2023"):
        cohort=[r for r in complete if r["day"].startswith(year)]
        annual[year]={"n":len(cohort),**{f:mean(r[f] for r in cohort) if cohort else None for f in fields}}
    n=len(complete)
    avail=n/len(rows) if rows else 0
    share=len(matched)/n if n else 0
    excess=mean(matched) if matched else None
    gate=(n>=30 and avail>=.95 and share>=.95 and excess is not None and excess>0
          and all(averages[f]>0 for f in fields[1:])
          and all(x["n"]>=10 and x["overlay_stress"]>0 for x in annual.values()))
    return {"status":"completed","events":len(rows),"complete":n,"availability":avail,
            "matched_share":share,"excess_bps":excess,"means_bps":averages,"annual":annual,
            "historical_stress_inference":inference(complete,"historical_stress"),
            "overlay_stress_inference":inference(complete,"overlay_stress"),
            "continuation_gate":gate},rows


def run(local,source,mode,workers):
    root=local/"reversal-validation-2022-23"
    root.mkdir(parents=True,exist_ok=True)
    bindings=source_bindings(source)
    plan=read(PLAN)
    ledger.register(plan)
    with a.RunLock(root/"run.lock"):
        if mode=="acquire":
            print("Required UTC hour files:",len(schedule()),flush=True)
            print("Acquisition:",acquire(local,root,workers),flush=True)
        data={}
        coverage={}
        hashes={}
        for symbol in SPECS:
            data[symbol]=prepared(local,root,source,symbol,bindings[symbol])
            hashes[symbol]=data[symbol][4]
            coverage[symbol]={"years":data[symbol][5],"qualified":qualified(data[symbol][5]),
                              "hours_present":sum(x is not None for x in hashes[symbol].values()),
                              "hours_required":len(hashes[symbol])}
        identity={"plan_sha256":digest(PLAN),"code_sha256":ledger.code_hash(),
                  "source_inputs_sha256":digest(source/"inputs.json"),
                  "hour_hashes":hashes}
        if mode!="validate":
            a.write_json_atomic(root/"coverage.json",{"coverage":coverage,"identity":identity})
            print("Coverage:",coverage,flush=True)
            return
        frozen=read(root/"coverage.json")
        if frozen["identity"]!=identity or frozen["coverage"]!=coverage:
            raise ValueError("Coverage identity differs; rerun technical coverage before validation")
        if (root/"report.json").exists():
            raise ValueError("Validation report already exists")
        attempt=ledger.start(plan["id"],identity,once=True)
        try:
            results={}
            artifacts={}
            for symbol in SPECS:
                if not coverage[symbol]["qualified"]:
                    results[symbol]={"status":"coverage_blocked"}
                    continue
                result,rows=evaluate(symbol,data[symbol])
                # Uniform columns even when early events have missing outcomes.
                keys=sorted({k for row in rows for k in row})
                path=root/(symbol+"-events.csv")
                csv_write(path,[{k:row.get(k) for k in keys} for row in rows])
                artifacts[path.name]=digest(path)
                results[symbol]=result
            report={"attempt":attempt,"plan":plan,"identity":identity,"coverage":coverage,
                    "results":results,"artifacts":artifacts}
            a.write_json_atomic(root/"report.json",report)
            ledger.finish(attempt,"completed",{"report_sha256":digest(root/"report.json")})
        except Exception as exc:
            ledger.finish(attempt,"error",{"error":str(exc)})
            raise
        print("Validation:",results,flush=True)
        print("Report:",root/"report.json",flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("coverage","acquire","validate"))
    parser.add_argument("--local",type=Path,required=True)
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--workers",type=int,default=8)
    parser.add_argument("--confirm-authorized",action="store_true",required=True)
    args=parser.parse_args()
    if not 1<=args.workers<=8:
        parser.error("Use 1..8 bounded download workers")
    run(args.local.resolve(),args.source.resolve(),args.mode,args.workers)


if __name__=="__main__":
    main()
