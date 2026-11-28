"""DATA-CONT-001 engineering only; no network or reserved data access."""
import argparse
import csv
import hashlib
import json
import math
import time
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from . import ledger

ROOT=ledger.ROOT
PLAN=ROOT/"experiments"/"data-cont-001.json"
RAW=ROOT/"local"/"data-cont-001"/"raw"
FIELDS=["timestamp_utc","bid","ask","bid_volume","ask_volume"]
DAYS=tuple(date(2019,1,7)+timedelta(days=i) for i in range(5))
FRAMES=(1,5,15,30,60,240,1440)


def read_day(path, day):
    payload=path.read_bytes()
    sha=hashlib.sha256(payload).hexdigest()
    if sha!=path.with_suffix(".sha256").read_text(encoding="ascii").strip():
        raise ValueError("Checksum mismatch: "+str(path))
    import io
    reader=csv.DictReader(io.StringIO(payload.decode("utf-8"),newline=""))
    if reader.fieldnames!=FIELDS:
        raise ValueError("Unexpected CSV schema")
    columns={k:[] for k in FIELDS}
    start=datetime.combine(day,datetime.min.time(),tzinfo=UTC)
    end=start+timedelta(days=1)
    prev=None
    for row in reader:
        if None in row or any(row[k] is None for k in FIELDS):
            raise ValueError("Malformed row")
        stamp=datetime.fromisoformat(row["timestamp_utc"])
        if stamp.utcoffset()!=timedelta(0) or not start<=stamp<end or stamp.microsecond%1000:
            raise ValueError("Invalid UTC timestamp")
        if prev is not None and stamp<prev:
            raise ValueError("Backward tick")
        values=[float(row[k]) for k in FIELDS[1:]]
        if not all(math.isfinite(v) for v in values) or not 0<values[0]<=values[1] or min(values[2:])<0:
            raise ValueError("Invalid price or volume")
        columns[FIELDS[0]].append(stamp)
        for k,v in zip(FIELDS[1:],values):
            columns[k].append(v)
        prev=stamp
    if not columns[FIELDS[0]]:
        raise ValueError("Empty day")
    return columns,sha,len(payload)


def convert(plan):
    import polars as pl
    a=ledger.start(plan["id"],{"source":"Dukascopy embedded JForex","user_attested_authorization":True,
                              "polars":pl.__version__,"plan_sha256":hashlib.sha256(PLAN.read_bytes()).hexdigest()})
    out=ROOT/"local"/"data-cont-001"/"results"/a
    out.mkdir(parents=True)
    manifest=out/"manifest.json"
    report={"attempt":a,"status":"in_progress","days":[]}
    started=time.perf_counter()
    def save():
        tmp=manifest.with_suffix(".tmp")
        tmp.write_text(json.dumps(report,indent=2),encoding="utf-8")
        tmp.replace(manifest)
    try:
        save()
        previous=None
        for day in DAYS:
            path=RAW/"XAUUSD"/day.isoformat()/"00.csv"
            cols,sha,size=read_day(path,day)
            stamps=cols["timestamp_utc"]
            gaps=[(b-a).total_seconds() for a,b in zip(stamps,stamps[1:])]
            cross=(stamps[0]-previous).total_seconds() if previous is not None else None
            previous=stamps[-1]
            df=pl.DataFrame(cols,schema={"timestamp_utc":pl.Datetime("ms","UTC"),
                                       **{k:pl.Float64 for k in FIELDS[1:]}})
            target=out/(day.isoformat()+".parquet")
            df.write_parquet(target,compression="zstd")
            if not df.equals(pl.read_parquet(target)):
                raise ValueError("Parquet roundtrip mismatch")
            midpoint=df.with_columns(((pl.col("bid")+pl.col("ask"))/2).alias("mid"))
            bars={}
            for minutes in FRAMES:
                grouped=(midpoint.group_by_dynamic("timestamp_utc",every=f"{minutes}m",
                         closed="left",label="left",start_by="window")
                         .agg(pl.col("mid").first().alias("open"),pl.col("mid").max().alias("high"),
                              pl.col("mid").min().alias("low"),pl.col("mid").last().alias("close"),
                              pl.len().alias("ticks")))
                if grouped["ticks"].sum()!=df.height:
                    raise ValueError("Bar tick count mismatch")
                grouped.write_parquet(out/f"{day}-M{minutes}.parquet",compression="zstd")
                bars[str(minutes)]=grouped.height
            report["days"].append({"date":str(day),"ticks":df.height,"raw_sha256":sha,"raw_bytes":size,
                "parquet_bytes":target.stat().st_size,"parquet_sha256":hashlib.sha256(target.read_bytes()).hexdigest(),
                "first_utc":stamps[0].isoformat(),"last_utc":stamps[-1].isoformat(),
                "max_internal_gap_seconds":max(gaps,default=0),"internal_gaps_over_60s":sum(g>60 for g in gaps),
                "tied_timestamp_pairs":sum(g==0 for g in gaps),"cross_day_gap_seconds":cross,"bars":bars})
            save()
        report["status"]="engineering_pass"
        report["elapsed_seconds"]=time.perf_counter()-started
        report["raw_bytes"]=sum(d["raw_bytes"] for d in report["days"])
        report["parquet_bytes"]=sum(d["parquet_bytes"] for d in report["days"])
        report["ticks"]=sum(d["ticks"] for d in report["days"])
        save()
        ledger.finish(a,"completed",{"manifest_sha256":hashlib.sha256(manifest.read_bytes()).hexdigest(),
                                     "ticks":report["ticks"],"raw_bytes":report["raw_bytes"],
                                     "parquet_bytes":report["parquet_bytes"]})
    except BaseException as exc:
        report["status"]="error"
        report["error_type"]=type(exc).__name__
        save()
        ledger.finish(a,"error",{"error_type":type(exc).__name__})
        raise
    print(json.dumps({**report,"manifest":str(manifest)},indent=2))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--register",action="store_true")
    p.add_argument("--convert",action="store_true")
    p.add_argument("--confirm-authorized",action="store_true")
    args=p.parse_args()
    plan=json.loads(PLAN.read_text(encoding="utf-8"))
    if plan["id"]!="DATA-CONT-001":
        raise ValueError("Unexpected plan")
    if args.register:
        ledger.register(plan)
        print("DATA-CONT-001 registered: five UTC days")
    if args.convert:
        if not args.confirm_authorized or not any(e["plan"]==plan["id"] and e["spec"]==plan for e in ledger.history()):
            p.error("Register before acquisition and confirm authorization")
        convert(plan)


if __name__=="__main__":
    main()
