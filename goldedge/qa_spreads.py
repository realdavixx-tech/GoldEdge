"""DATA-QA-001: quote-weighted spread and activity diagnostics, discovery only."""
import argparse
import csv
import json
import math
import multiprocessing as mp
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
from datetime import datetime, timezone, timedelta, date
from . import ledger
from .continuous_full import DAYS, digest, write_json, worker_init
from .data_qa import PLAN, SOURCE, SOURCE_ID, EXPECTED_TICKS, bind_manifest, require
from .qa_sessions import BASE, INTEGRITY_ID, ny

COVERAGE_ID="00e33029-db28-4f07-857d-2a5e73e3357a"
CAP=10000
STEPS={"usd":0.01,"bps":0.1}
PERCENTILES=(50,90,95,99)


def quantiles(hist,step):
    total=sum(hist.values())
    require(total>0,"Empty histogram")
    result={}
    cum=0
    pending=list(PERCENTILES)
    for k,n in sorted(hist.items()):
        cum+=n
        while pending and cum*100>=pending[0]*total:
            p=pending.pop(0)
            result[f"p{p}"]=[round(k*step,8),None if k==CAP else round((k+1)*step,8)]
    require(not pending,"Histogram rank mismatch")
    return result


def london(t):
    def last_sunday(month):
        d=date(t.year,month,31)
        return d-timedelta(days=(d.weekday()+1)%7)
    start=datetime.combine(last_sunday(3),datetime.min.time(),timezone.utc)+timedelta(hours=1)
    end=datetime.combine(last_sunday(10),datetime.min.time(),timezone.utc)+timedelta(hours=1)
    return t.astimezone(timezone(timedelta(hours=int(start<=t<end))))


def labels(t):
    n=ny(t).hour
    l=london(t).hour
    a,b=8<=l<17,8<=n<16
    return {"year":str(t.year),"utc_hour":str(t.hour).zfill(2),
            "ny_hour":str(n).zfill(2),"london_hour":str(l).zfill(2),
            "session":"overlap" if a and b else "London_only" if a else "NY_only" if b else "other",
            "settlement_proxy":f"NY_{n:02d}" if n in (16,17,18) else "other"}


def profile_frame(df,pl):
    require(df.height>0,"Empty tick frame")
    f=df.with_columns(
        (pl.col("timestamp_utc").cast(pl.Int64)//3600000).alias("hour"),
        (pl.col("ask")-pl.col("bid")).alias("usd"),
        ((pl.col("bid")+pl.col("ask"))/2).alias("mid"))
    require(f.select((pl.col("usd")<0).any()).item()==False,"Negative spread")
    f=f.with_columns((10000*pl.col("usd")/pl.col("mid")).alias("bps"),
                    pl.col("timestamp_utc").cast(pl.Int64).diff().alias("dt"),
                    pl.col("mid").log().diff().alias("ret"))
    valid=(pl.col("hour").diff()==0)&(pl.col("dt")>0)&(pl.col("dt")<=60000)
    f=f.with_columns(pl.when(valid).then(pl.col("ret")**2).otherwise(None).alias("rv"))
    agg=[pl.len().alias("quotes"),(pl.col("usd")==0).sum().alias("zero_spread"),
         pl.col("rv").sum().alias("rv"),pl.col("rv").count().alias("rv_pairs")]
    for col in ("usd","bps","bid_volume","ask_volume"):
        for op in ("min","max","sum"):
            agg.append(getattr(pl.col(col),op)().alias(f"{col}_{op}"))
    result=f.group_by("hour").agg(*agg).sort("hour").to_dicts()
    mapping={r["hour"]:r for r in result}
    for unit,step in STEPS.items():
        bins=f.select("hour",(pl.col(unit)/step).floor().clip(0,CAP).cast(pl.Int32).alias("bin"))
        for r in result:
            r[unit+"_hist"]={}
        for h,k,n in bins.group_by("hour","bin").len().iter_rows():
            mapping[h][unit+"_hist"][k]=n
        for r in result:
            require(sum(r[unit+"_hist"].values())==r["quotes"],"Histogram count mismatch")
    return result


def job(day,row):
    import polars as pl
    folder=SOURCE/str(day.year)/str(day)
    path=folder/"ticks.parquet"
    require(digest(path)==row["files"]["ticks.parquet"],"Tick checksum mismatch: "+str(day))
    df=pl.read_parquet(path)
    require(df.height==row["ticks"],"Tick count mismatch: "+str(day))
    result=profile_frame(df,pl)
    require(sum(r["quotes"] for r in result)==df.height,"Hourly count mismatch")
    return result


def group_summary(rows):
    total=sum(r["quotes"] for r in rows)
    out={"quotes":total,"observed_hours":len(rows),"zero_spread":sum(r["zero_spread"] for r in rows),
         "rv_pairs":sum(r["rv_pairs"] for r in rows),"rv_sum":math.fsum(r["rv"] for r in rows)}
    for unit in ("usd","bps","bid_volume","ask_volume"):
        out[unit]={"min":min(r[unit+"_min"] for r in rows),
                   "max":max(r[unit+"_max"] for r in rows),
                   "mean":math.fsum(r[unit+"_sum"] for r in rows)/total}
        if unit in STEPS:
            hist=Counter()
            for r in rows:
                hist.update(r[unit+"_hist"])
            require(sum(hist.values())==total,"Pooled histogram mismatch")
            out[unit]["quantile_bounds"]=quantiles(hist,STEPS[unit])
            out[unit]["histogram"]={str(k):v for k,v in sorted(hist.items())}
    return out


def checked_report(records,attempt,stage):
    matches=[e for e in records if e["plan"]=="DATA-QA-001" and e["attempt"]==attempt and e["status"]=="inconclusive"]
    require(len(matches)==1,"Missing prior audit result: "+stage)
    p=BASE/attempt/"report.json"
    require(digest(p)==matches[0]["evidence"]["report_sha256"],"Audit report checksum mismatch")
    r=json.loads(p.read_text(encoding="utf-8"))
    require(r["stage"]==stage,"Wrong audit stage")
    return r


def run(workers):
    import polars as pl
    plan=json.loads(PLAN.read_text(encoding="utf-8"))
    records=list(ledger.history())
    require(any(e["plan"]==plan["id"] and e["spec"]==plan for e in records),"Register first")
    integ=checked_report(records,INTEGRITY_ID,"integrity")
    cov=checked_report(records,COVERAGE_ID,"coverage_diagnostics")
    require(integ["technical_status"]=="passed" and integ["source_attempt"]==SOURCE_ID,"Integrity prerequisite failed")
    require(cov["research_suitability"]=="inconclusive","Unexpected coverage state")
    method=ledger.ROOT/"docs"/"QA_SPREAD_METHOD.md"
    a=ledger.start(plan["id"],{"stage":"spread_activity","source_attempt":SOURCE_ID,
                               "integrity_attempt":INTEGRITY_ID,"coverage_attempt":COVERAGE_ID,
                               "plan_sha256":digest(PLAN),"method_sha256":digest(method),
                               "workers":workers,"polars":pl.__version__,"user_attested_authorization":True})
    out=BASE/a
    out.mkdir(parents=True)
    path=out/"report.json"
    pool=None
    pending={}
    hourly=[]
    try:
        rows=bind_manifest(SOURCE/"manifest.json",records)
        jobs=[(d,r) for d,r in zip(DAYS,rows) if r["status"]=="saved"]
        pool=ProcessPoolExecutor(max_workers=workers,mp_context=mp.get_context("spawn"),initializer=worker_init)
        iterator=iter(jobs)
        def submit():
            item=next(iterator,None)
            if item:
                pending[pool.submit(job,*item)]=item[0]
        for _ in range(min(workers,len(jobs))):
            submit()
        done=0
        while pending:
            finished,_=wait(pending,return_when=FIRST_COMPLETED)
            for f in finished:
                pending.pop(f)
                hourly.extend(f.result())
                done+=1
                if done%50==0 or done==len(jobs):
                    print(f"Profiled {done}/{len(jobs)} saved days",flush=True)
                submit()
        pool.shutdown()
        pool=None
        hourly.sort(key=lambda r:r["hour"])
        require(len({r["hour"] for r in hourly})==len(hourly),"Duplicate hour")
        require(sum(r["quotes"] for r in hourly)==EXPECTED_TICKS,"Total quote count mismatch")
        ranked=sorted((r for r in hourly if r["rv_pairs"]>0),key=lambda r:(r["rv"],r["hour"]))
        for i,r in enumerate(ranked):
            r["rv_quartile"]="Q"+str(1+4*i//len(ranked))
        groups=defaultdict(list)
        for r in hourly:
            t=datetime.fromtimestamp(r["hour"]*3600,timezone.utc)
            r.update(labels(t))
            r["timestamp_utc"]=t.isoformat()
            r.setdefault("rv_quartile","unavailable")
            for key in ("year","utc_hour","ny_hour","london_hour","session","settlement_proxy","rv_quartile"):
                groups[(key,r[key])].append(r)
        report={"stage":"spread_activity","research_suitability":"inconclusive","source_attempt":SOURCE_ID,
                "integrity_attempt":INTEGRITY_ID,"coverage_attempt":COVERAGE_ID,
                "observed_hours":len(hourly),"all_calendar_hours":len(DAYS)*24,
                "all":group_summary(hourly),"groups":{}}
        for (key,value),rs in sorted(groups.items()):
            report["groups"].setdefault(key,{})[value]=group_summary(rs)
        with (out/"hourly.csv").open("w",encoding="utf-8",newline="") as f:
            fields=[k for k in hourly[0] if not k.endswith("_hist")]
            writer=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore")
            writer.writeheader()
            writer.writerows(hourly)
        write_json(out/"issues.json",[{"timestamp_utc":r["timestamp_utc"],"zero_spread":r["zero_spread"]}
                                    for r in hourly if r["zero_spread"]])
        report["hourly_sha256"]=digest(out/"hourly.csv")
        report["issues_sha256"]=digest(out/"issues.json")
        report["method_sha256"]=digest(method)
        write_json(path,report)
        ledger.finish(a,"inconclusive",{"stage":"spread_activity","research_suitability":"inconclusive",
                      "report_sha256":digest(path),"ticks":report["all"]["quotes"]})
    except BaseException as exc:
        if pool is not None:
            pool.shutdown(wait=True,cancel_futures=True)
        write_json(path,{"status":"error","detail":str(exc)})
        ledger.finish(a,"error",{"report_sha256":digest(path),"error_type":type(exc).__name__})
        raise
    def compact(r):
        return {k:({x:y for x,y in v.items() if x!="histogram"} if isinstance(v,dict) else v) for k,v in r.items()}
    print(json.dumps({"stage":report["stage"],"research_suitability":"inconclusive",
                      "observed_hours":len(hourly),"all":compact(report["all"]),
                      "yearly":{k:compact(v) for k,v in report["groups"]["year"].items()},
                      "sessions":{k:compact(v) for k,v in report["groups"]["session"].items()},
                      "report":str(path)},indent=2))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workers",type=int,choices=range(1,17),default=8)
    p.add_argument("--confirm-authorized",action="store_true")
    args=p.parse_args()
    if not args.confirm_authorized:
        p.error("Confirm applicable data-use authorization")
    run(args.workers)


if __name__=="__main__":
    main()
