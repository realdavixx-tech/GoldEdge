"""DATA-QA-001 stage A: discovery-only integrity and gap inventory.

No network, no strategy metrics, no modification of source files.
A technical pass is not a research-suitability pass.
"""
import argparse
import json
import math
import multiprocessing as mp
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
from datetime import date, datetime, timedelta
from . import ledger
from .continuous import read_day, FIELDS, FRAMES
from .continuous_full import BASE, RAW, DAYS, digest, inspect, write_json, worker_init

PLAN = ledger.ROOT / "experiments" / "data-qa-001.json"
SOURCE_ID = "44abfe93-04b1-45c2-988c-42307e33be72"
SOURCE = BASE / "results" / SOURCE_ID
EXPECTED_COUNTS = {"saved":2176,"weekend_empty_unverified":369,
                   "reviewed_empty":2,"holiday_empty_unverified":10}
EXPECTED_TICKS = 299464400
EXPECTED_FILES = {"ticks.parquet", *(f"M{m}.parquet" for m in FRAMES)}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def bind_manifest(manifest, records):
    matches = [e for e in records if e["plan"]=="DATA-CONT-002" and
               e["attempt"]==SOURCE_ID and e["status"]=="completed"]
    require(len(matches)==1,"Completed source ledger record absent or ambiguous")
    evidence=matches[0]["evidence"]
    require(digest(manifest)==evidence["manifest_sha256"],"Manifest/ledger hash mismatch")
    data=json.loads(manifest.read_text(encoding="utf-8"))
    require(data["status"]==evidence["status"]=="archive_accounted_for","Source status mismatch")
    rows=data["rows"]
    require([r["date"] for r in rows]==[str(d) for d in DAYS],"Calendar/order mismatch")
    require(dict(Counter(r["status"] for r in rows))==data["counts"]==evidence["counts"]==EXPECTED_COUNTS,
            "Calendar status counts mismatch")
    require(sum(r.get("ticks",0) for r in rows)==data["ticks"]==evidence["ticks"]==EXPECTED_TICKS,
            "Source tick count mismatch")
    for field in ("raw_bytes","tick_parquet_bytes"):
        require(sum(r.get(field,0) for r in rows)==data[field],"Manifest total mismatch: "+field)
    return rows


def reconstruct(df, minutes, pl):
    # Independent integer UTC bucket calculation, not group_by_dynamic.
    width=minutes*60000
    buckets=df.with_columns(
        ((pl.col("timestamp_utc").cast(pl.Int64)//width)*width)
        .cast(pl.Datetime("ms","UTC")).alias("bucket"),
        ((pl.col("bid")+pl.col("ask"))/2).alias("mid"))
    return (buckets.group_by("bucket",maintain_order=True)
            .agg(pl.col("mid").first().alias("open"),pl.col("mid").max().alias("high"),
                 pl.col("mid").min().alias("low"),pl.col("mid").last().alias("close"),
                 pl.len().alias("ticks"))
            .rename({"bucket":"timestamp_utc"}))


def audit_day(day, raw, folder, row):
    import polars as pl
    require(set(row["files"])==EXPECTED_FILES,"Unexpected manifest file names")
    require({p.name for p in folder.iterdir()}==EXPECTED_FILES|{"day.json"},"Output inventory mismatch")
    require(json.loads((folder/"day.json").read_text(encoding="utf-8"))==
            {k:v for k,v in row.items() if k!="status"},"Daily report mismatch")
    cols,sha,size=read_day(raw,day)
    require(sha==row["raw_sha256"] and size==row["raw_bytes"],"Raw identity mismatch")
    schema={"timestamp_utc":pl.Datetime("ms","UTC"),**{k:pl.Float64 for k in FIELDS[1:]}}
    expected=pl.DataFrame(cols,schema=schema)
    require(expected.height==row["ticks"],"Daily tick count mismatch")
    for name in sorted(EXPECTED_FILES):
        require(digest(folder/name)==row["files"][name],"Output checksum mismatch: "+name)
    require((folder/"ticks.parquet").stat().st_size==row["tick_parquet_bytes"],"Parquet size mismatch")
    df=pl.read_parquet(folder/"ticks.parquet")
    require(df.schema==expected.schema and df.equals(expected),"Raw-to-tick mismatch")
    del expected
    stamps=cols["timestamp_utc"]
    gaps=[]
    ties=0
    max_gap=0
    for a,b in zip(stamps,stamps[1:]):
        dt=(b-a).total_seconds()
        max_gap=max(max_gap,dt)
        ties+=dt==0
        if dt>60:
            gaps.append({"from_utc":a.isoformat(),"to_utc":b.isoformat(),"seconds":dt})
    require(stamps[0].isoformat()==row["first_utc"] and stamps[-1].isoformat()==row["last_utc"],
            "First/last timestamp mismatch")
    require(len(gaps)==row["internal_gaps_over_60s"] and max_gap==row["max_internal_gap_seconds"]
            and ties==row["tied_timestamp_pairs"],"Daily gap/tie summary mismatch")
    duplicates=df.height-df.n_unique()
    for minutes in FRAMES:
        actual=pl.read_parquet(folder/f"M{minutes}.parquet")
        bars=reconstruct(df,minutes,pl)
        require(actual.schema==bars.schema and actual.equals(bars),"Bar mismatch: M"+str(minutes))
        require(bars["ticks"].sum()==df.height,"Bar count mismatch")
    return {"date":str(day),"status":"saved","ticks":df.height,
            "first_utc":row["first_utc"],"last_utc":row["last_utc"],
            "tied_timestamp_pairs":ties,"duplicate_excess_records":duplicates,
            "internal_gaps_over_60s":len(gaps),"max_internal_gap_seconds":max_gap,
            "gaps":gaps}


def audit_job(job):
    day,raw,folder,row=job
    try:
        return audit_day(day,raw,folder,row)
    except (ValueError, FileNotFoundError) as exc:
        return {"date":str(day),"status":"integrity_failure","detail":str(exc)}


def run(workers):
    import polars as pl
    plan=json.loads(PLAN.read_text(encoding="utf-8"))
    history=list(ledger.history())
    require(any(e["plan"]==plan["id"] and e["spec"]==plan for e in history),"Register first")
    a=ledger.start(plan["id"],{"stage":"integrity","source_attempt":SOURCE_ID,
                               "plan_sha256":digest(PLAN),"workers":workers,"polars":pl.__version__})
    out=ledger.ROOT/"local"/"data-qa-001"/"results"/a
    out.mkdir(parents=True)
    report_path=out/"report.json"
    results={}
    started=time.monotonic()
    pool=None
    pending={}
    try:
        rows=bind_manifest(SOURCE/"manifest.json",history)
        jobs=[]
        for day,row in zip(DAYS,rows):
            status,path=inspect(day,verify=False)
            require(status==row["status"],"Raw status mismatch: "+str(day))
            folder=SOURCE/str(day.year)/str(day)
            if status=="saved":
                jobs.append((day,path,folder,row))
            else:
                require(not folder.exists(),"Unexpected derived folder: "+str(day))
                require(digest(path)==row["evidence_sha256"],"Missing evidence hash mismatch: "+str(day))
                results[str(day)]={"date":str(day),"status":status,"closure_verified":False,
                                   "evidence_sha256":row["evidence_sha256"]}
        # Check exact day directory inventory without reading off-calendar price data.
        actual={p.name for p in (RAW/"XAUUSD").iterdir() if p.is_dir()}
        require(actual=={str(d) for d in DAYS},"Raw day directory inventory mismatch")
        actual_derived={p.relative_to(SOURCE).as_posix() for y in SOURCE.iterdir() if y.is_dir()
                        for p in y.iterdir() if p.is_dir()}
        require(actual_derived=={f"{d.year}/{d}" for d,_,_,_ in jobs},"Derived day inventory mismatch")
        pool=ProcessPoolExecutor(max_workers=workers,mp_context=mp.get_context("spawn"),initializer=worker_init)
        iterator=iter(jobs)
        def submit_one():
            job=next(iterator,None)
            if job:
                pending[pool.submit(audit_job,job)]=job[0]
        for _ in range(min(workers,len(jobs))):
            submit_one()
        done_count=0
        while pending:
            finished,_=wait(pending,return_when=FIRST_COMPLETED)
            for f in finished:
                day=pending.pop(f)
                results[str(day)]=f.result()
                done_count+=1
                if done_count%25==0 or done_count==len(jobs):
                    print(f"Audited {done_count}/{len(jobs)} saved days",flush=True)
                submit_one()
        pool.shutdown()
        pool=None
        ordered=[results[str(d)] for d in DAYS]
        saved=[r for r in ordered if r["status"]=="saved"]
        failures=[r for r in ordered if r["status"]=="integrity_failure"]
        cross=[]
        for left,right in zip(saved,saved[1:]):
            # A failed day between endpoints is not a verified gap.
            seconds=(datetime.fromisoformat(right["first_utc"])-datetime.fromisoformat(left["last_utc"])).total_seconds()
            cross.append({"from_utc":left["last_utc"],"to_utc":right["first_utc"],"seconds":seconds,
                          "classification":"unverified"})
        issues=failures+[r for r in ordered if r["status"] not in ("saved","integrity_failure")]
        issues += [{"date":r["date"],"status":"duplicate_records_flag","count":r["duplicate_excess_records"]}
                   for r in saved if r["duplicate_excess_records"]]
        report={"stage":"integrity","technical_status":"failed" if failures else "passed",
                "research_suitability":"inconclusive","source_attempt":SOURCE_ID,
                "source_manifest_sha256":digest(SOURCE/"manifest.json"),
                "days":ordered,"verified_ticks":sum(r["ticks"] for r in saved),
                "verified_saved_days":len(saved),"integrity_failures":len(failures),
                "missing_days":sum(r["status"] not in ("saved","integrity_failure") for r in ordered),
                "duplicate_excess_records":sum(r["duplicate_excess_records"] for r in saved),
                "tied_timestamp_pairs":sum(r["tied_timestamp_pairs"] for r in saved),
                "internal_gaps_over_60s":sum(r["internal_gaps_over_60s"] for r in saved),
                "cross_day_boundaries":cross,"elapsed_seconds":time.monotonic()-started}
        write_json(report_path,report)
        write_json(out/"issues.json",issues)
        summary={k:v for k,v in report.items() if k not in ("days","cross_day_boundaries")}
        (out/"report.md").write_text("# DATA-QA-001 integrity stage\n\n"+
            "\n".join(f"- {k}: {v}" for k,v in summary.items())+
            "\n\nNo closure classification or research eligibility established. Review gap inventory and later spread/session audit.\n",
            encoding="utf-8")
        ledger.finish(a,"rejected" if failures else "inconclusive",
                      {**summary,"report_sha256":digest(report_path),"issues_sha256":digest(out/"issues.json")})
    except BaseException as exc:
        if pool is not None:
            pool.shutdown(wait=True,cancel_futures=True)
        write_json(report_path,{"stage":"integrity","status":"error","error_type":type(exc).__name__,
                                "detail":str(exc),"days":[results[k] for k in sorted(results)]})
        ledger.finish(a,"error",{"report_sha256":digest(report_path),"error_type":type(exc).__name__})
        raise
    print(json.dumps({**summary,"report":str(report_path)},indent=2))
    return not failures


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workers",type=int,choices=range(1,17),default=8)
    p.add_argument("--confirm-authorized",action="store_true")
    args=p.parse_args()
    if not args.confirm_authorized:
        p.error("Confirm applicable data-use authorization")
    if not run(args.workers):
        raise SystemExit(1)


if __name__=="__main__":
    main()
