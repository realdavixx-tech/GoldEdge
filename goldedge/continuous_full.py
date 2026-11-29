"""DATA-CONT-002: offline discovery-only archive audit and conversion."""
import argparse
import csv
import hashlib
import json
import os
from datetime import date,timedelta
from . import ledger
from .continuous import read_day,FIELDS,FRAMES

ROOT=ledger.ROOT
PLAN=ROOT/"experiments"/"data-cont-002.json"
BASE=ROOT/"local"/"data-cont-002"
RAW=BASE/"raw"
DAYS=tuple(date(2015,1,1)+timedelta(days=i) for i in range((date(2022,1,1)-date(2015,1,1)).days))


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def holiday_candidates():
    with (ROOT/"experiments"/"xauusd-holiday-candidates.csv").open(encoding="utf-8",newline="") as f:
        rows=list(csv.DictReader(f))
    result={date.fromisoformat(r["date"]):r["holiday"] for r in rows}
    if len(result)!=len(rows) or any(d not in DAYS or not name.strip() for d,name in result.items()):
        raise ValueError("Invalid holiday candidate calendar")
    return result


def inspect(day,raw=RAW,verify=False):
    path=raw/"XAUUSD"/str(day)/"00.csv"
    sha=path.with_suffix(".sha256")
    empty=path.with_suffix(".empty")
    reviewed=path.with_suffix(".reviewed-empty")
    holiday=path.with_suffix(".holiday-empty")
    if sum(p.exists() for p in (empty,reviewed,holiday))>1:
        raise ValueError("Conflicting missing markers: "+str(day))
    if path.exists() or sha.exists():
        if empty.exists() or reviewed.exists() or holiday.exists() or not path.is_file() or not sha.is_file():
            raise ValueError("Incomplete/conflicting archive: "+str(day))
        if verify and digest(path)!=sha.read_text(encoding="ascii").strip():
            raise ValueError("Checksum mismatch: "+str(day))
        return "saved",path
    if holiday.exists():
        if day not in holiday_candidates() or not holiday.read_text(encoding="utf-8").strip():
            raise ValueError("Invalid holiday evidence: "+str(day))
        return "holiday_empty_unverified",holiday
    if reviewed.exists():
        if not reviewed.read_text(encoding="utf-8").strip():
            raise ValueError("Missing review evidence: "+str(day))
        return "reviewed_empty",reviewed
    if empty.exists():
        if day.weekday()<5:
            raise ValueError("Unreviewed weekday empty: "+str(day))
        return "weekend_empty_unverified",empty
    return "pending",path


def scan(raw=RAW,verify=False):
    from collections import Counter
    counts=Counter()
    for day in DAYS:
        status,_=inspect(day,raw,verify)
        counts[status]+=1
    return dict(counts)


def write_json(path,obj):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj,indent=2),encoding="utf-8")
    os.replace(tmp,path)


def convert_day(day,path,folder,pl):
    cols,sha,size=read_day(path,day)
    stamps=cols["timestamp_utc"]
    gaps=[(b-a).total_seconds() for a,b in zip(stamps,stamps[1:])]
    df=pl.DataFrame(cols,schema={"timestamp_utc":pl.Datetime("ms","UTC"),
                               **{k:pl.Float64 for k in FIELDS[1:]}})
    folder.mkdir(parents=True,exist_ok=True)
    target=folder/"ticks.parquet"
    temp=folder/"ticks.tmp"
    df.write_parquet(temp,compression="zstd")
    if not df.equals(pl.read_parquet(temp)):
        raise ValueError("Tick roundtrip mismatch: "+str(day))
    os.replace(temp,target)
    hashes={"ticks.parquet":digest(target)}
    midpoint=df.with_columns(((pl.col("bid")+pl.col("ask"))/2).alias("mid"))
    for minutes in FRAMES:
        bars=(midpoint.group_by_dynamic("timestamp_utc",every=f"{minutes}m",closed="left",label="left",start_by="window")
              .agg(pl.col("mid").first().alias("open"),pl.col("mid").max().alias("high"),
                   pl.col("mid").min().alias("low"),pl.col("mid").last().alias("close"),pl.len().alias("ticks")))
        if bars["ticks"].sum()!=df.height:
            raise ValueError("Bar tick count mismatch")
        name=f"M{minutes}.parquet"
        temp=folder/(name+".tmp")
        bars.write_parquet(temp,compression="zstd")
        if not bars.equals(pl.read_parquet(temp)):
            raise ValueError("Bar roundtrip mismatch")
        os.replace(temp,folder/name)
        hashes[name]=digest(folder/name)
    result={"date":str(day),"raw_sha256":sha,"raw_bytes":size,"ticks":df.height,
            "first_utc":stamps[0].isoformat(),"last_utc":stamps[-1].isoformat(),
            "internal_gaps_over_60s":sum(g>60 for g in gaps),"max_internal_gap_seconds":max(gaps,default=0),
            "tied_timestamp_pairs":sum(g==0 for g in gaps),"tick_parquet_bytes":target.stat().st_size,
            "files":hashes}
    write_json(folder/"day.json",result)
    return result


def convert(plan,allow_partial):
    import polars as pl
    counts=scan(verify=True)
    if counts.get("pending",0) and not allow_partial:
        raise ValueError("Archive incomplete; use --partial for engineering pilot only")
    a=ledger.start(plan["id"],{"source":"Dukascopy embedded JForex","polars":pl.__version__,
                               "user_attested_authorization":True,"partial":allow_partial,
                               "plan_sha256":digest(PLAN)})
    out=BASE/"results"/a
    out.mkdir(parents=True)
    manifest=out/"manifest.json"
    rows=[]
    try:
        for day in DAYS:
            status,path=inspect(day,verify=False)
            row={"date":str(day),"status":status}
            if status=="saved":
                folder=out/str(day.year)/str(day)
                row.update(convert_day(day,path,folder,pl))
            elif status!="pending":
                row["evidence_sha256"]=digest(path)
            rows.append(row)
            if day.day==1:
                print("Processed through",day,flush=True)
                write_json(manifest,{"status":"in_progress","rows":rows})
        state="partial_engineering" if counts.get("pending",0) else "archive_accounted_for"
        report={"status":state,"counts":counts,"rows":rows,"ticks":sum(r.get("ticks",0) for r in rows),
                "raw_bytes":sum(r.get("raw_bytes",0) for r in rows),
                "tick_parquet_bytes":sum(r.get("tick_parquet_bytes",0) for r in rows)}
        write_json(manifest,report)
        ledger.finish(a,"inconclusive" if state=="partial_engineering" else "completed",
                      {"manifest_sha256":digest(manifest),"counts":counts,"ticks":report["ticks"],"status":state})
    except BaseException as exc:
        write_json(manifest,{"status":"error","rows":rows,"error_type":type(exc).__name__})
        ledger.finish(a,"error",{"manifest_sha256":digest(manifest),"error_type":type(exc).__name__})
        raise
    print(json.dumps({k:v for k,v in report.items() if k!="rows"}|{"manifest":str(manifest)},indent=2))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--register",action="store_true")
    p.add_argument("--verify",action="store_true")
    p.add_argument("--convert",action="store_true")
    p.add_argument("--partial",action="store_true")
    p.add_argument("--confirm-authorized",action="store_true")
    args=p.parse_args()
    plan=json.loads(PLAN.read_text(encoding="utf-8"))
    if plan["id"]!="DATA-CONT-002" or len(DAYS)!=2557:
        raise ValueError("Unexpected protocol")
    if args.register:
        ledger.register(plan)
        print("DATA-CONT-002 registered: 2557 calendar days")
    if args.convert:
        if not args.confirm_authorized or not any(e["plan"]==plan["id"] and e["spec"]==plan for e in ledger.history()):
            p.error("Register first and confirm applicable authorization")
        convert(plan,args.partial)
    else:
        print(json.dumps({"calendar_days":len(DAYS),"checksum_verified":args.verify,"counts":scan(verify=args.verify)},indent=2))


if __name__=="__main__":
    main()
