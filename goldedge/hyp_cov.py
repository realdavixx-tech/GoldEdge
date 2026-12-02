"""HYP-COV-001: timing-only feasibility. No prices, returns or strategy P&L."""
import argparse
import csv
import hashlib
import io
import json
import time
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from . import ledger
from .continuous_full import DAYS, digest, write_json
from .data_qa import SOURCE, SOURCE_ID, require
from .discovery_replay import DiscoveryArchive, bounds, MISSING
from .qa_sessions import local_to_utc, schedule
from .qa_clock import reference_label

PLAN=ledger.ROOT/"experiments"/"hyp-cov-001.json"
BASE=ledger.ROOT/"local"/"hyp-cov-001"/"results"
AGES=(5,10,60)
HOLD=300000
LATENCY=250
WINDOW=5000


def stamps_for_day(archive,day,*,source=SOURCE):
    """Bind actual bytes to the QA-verified source; decode timestamp column only."""
    import polars as pl
    start,end=bounds(day)
    row=archive.rows[day]
    if row["status"] in MISSING:
        return row["status"],[],[]
    require(row["status"]=="saved","Unexpected archive status")
    path=source/str(day.year)/str(day)/"ticks.parquet"
    blob=path.read_bytes()
    require(hashlib.sha256(blob).hexdigest()==row["files"]["ticks.parquet"],"Tick checksum mismatch")
    df=pl.read_parquet(io.BytesIO(blob),columns=["timestamp_utc"])
    require(dict(df.schema)=={"timestamp_utc":pl.Datetime("ms","UTC")},"Timestamp schema mismatch")
    require(df.height==row["ticks"] and df.height>0,"Tick count mismatch")
    t=pl.col("timestamp_utc").cast(pl.Int64)
    bad=df.select((t.is_null()|(t<start)|(t>=end)|(t.diff()<=0).fill_null(False)).any()).item()
    require(not bad,"Invalid timestamp sequence")
    gaps=df.with_row_index("i").filter(t.diff()>60000)["i"].to_list()
    return "saved",df["timestamp_utc"].cast(pl.Int64).to_list(),gaps


def decision_times(day):
    if day.weekday()>=5:
        return
    base=local_to_utc(day,9)+timedelta(minutes=5)
    for k in range(12):
        yield base+timedelta(minutes=15*k)


def first_in_window(stamps,ready):
    i=bisect_left(stamps,ready)
    return i if i<len(stamps) and stamps[i]<=ready+WINDOW else None


def slot(stamps,gap_ends,t,closed,age):
    """One exclusive readiness reason; exit and long-gap outcomes are separate."""
    row={"reason":"reference_closed","start_age_ms":None,"end_age_ms":None,
         "entry_ms":None,"exit_ms":None,"exit_available":False,"long_gap":None}
    if closed:
        return row
    a=t-HOLD
    i,j=bisect_left(stamps,a)-1,bisect_left(stamps,t)-1
    row["start_age_ms"]=a-stamps[i] if i>=0 else None
    row["end_age_ms"]=t-stamps[j] if j>=0 else None
    if i<0 or j<0:
        row["reason"]="no_prior_endpoint"
    elif row["start_age_ms"]>age*1000 or row["end_age_ms"]>age*1000:
        row["reason"]="stale_endpoint"
    else:
        e=first_in_window(stamps,t+LATENCY)
        if e is None:
            row["reason"]="entry_missing"
        else:
            row["reason"]="joint_ready"
            row["entry_ms"]=stamps[e]
            x=first_in_window(stamps,stamps[e]+HOLD+LATENCY)
            if x is not None:
                row["exit_ms"]=stamps[x]
                row["exit_available"]=True
                row["long_gap"]=bisect_right(gap_ends,x)>bisect_right(gap_ends,i)
    return row


def add(counts,row):
    counts["slots"]+=1
    counts[row["reason"]]+=1
    if row["reason"]=="joint_ready":
        if row["exit_available"]:
            counts["exit_available"]+=1
            counts["long_gap" if row["long_gap"] else "no_long_gap"]+=1
        else:
            counts["exit_missing"]+=1


def summarize(c):
    n=c["slots"]-c["reference_closed"]
    ready=c["joint_ready"]
    exits=c["exit_available"]
    require(c["slots"]==c["reference_closed"]+c["no_prior_endpoint"]+
            c["stale_endpoint"]+c["entry_missing"]+ready,"Readiness partition mismatch")
    require(ready==exits+c["exit_missing"],"Exit partition mismatch")
    require(exits==c["long_gap"]+c["no_long_gap"],"Gap partition mismatch")
    return {**{k:c[k] for k in ("slots","reference_closed","no_prior_endpoint",
              "stale_endpoint","entry_missing","joint_ready","exit_available",
              "exit_missing","long_gap","no_long_gap")},
            "reference_open":n,"joint_ready_pct":100*ready/n if n else None,
            "exit_available_pct":100*exits/ready if ready else None}


def passes(c):
    # Compare integer counts, not rounded display percentages.
    n=c["reference_open"]
    r=c["joint_ready"]
    return n>0 and r>0 and 100*r>=95*n and 100*c["exit_available"]>=99*r


def run():
    import polars as pl
    plan=json.loads(PLAN.read_text(encoding="utf-8"))
    records=list(ledger.history())
    require(any(e["plan"]==plan["id"] and e["spec"]==plan for e in records),"Register exact plan first")
    archive=DiscoveryArchive()
    attempt=ledger.start(plan["id"],{"source_attempt":SOURCE_ID,"plan_sha256":digest(PLAN),
          "manifest_sha256":digest(SOURCE/"manifest.json"),"polars":pl.__version__,
          "user_attested_authorization":True})
    out=BASE/attempt
    out.mkdir(parents=True)
    path=out/"report.json"
    started=time.monotonic()
    try:
        grouped=defaultdict(Counter)
        total_ticks=0
        slots_path=out/"slots.csv"
        with slots_path.open("w",encoding="utf-8",newline="") as f:
            w=csv.DictWriter(f,fieldnames=["date_ny","decision_utc","archive_status","age_seconds",
                 "reason","start_age_ms","end_age_ms","entry_ms","exit_ms","exit_available","long_gap"])
            w.writeheader()
            for index,day in enumerate(DAYS,1):
                status,stamps,gaps=stamps_for_day(archive,day)
                total_ticks+=len(stamps)
                day_start,day_end=bounds(day)
                intervals=schedule(day)
                for dt in decision_times(day):
                    t=int(dt.timestamp())*1000
                    require(day_start<=t-HOLD and t+360000<day_end,"Slot crosses UTC date")
                    closed=any(reference_label(dt+timedelta(minutes=m),intervals)!="open_reference"
                               for m in range(-5,7))
                    for age in AGES:
                        row=slot(stamps,gaps,t,closed,age)
                        w.writerow({"date_ny":str(day),"decision_utc":dt.isoformat(),
                                    "archive_status":status,"age_seconds":age,**row})
                        add(grouped[(str(day.year),age)],row)
                        add(grouped[("all",age)],row)
                if index%250==0 or index==len(DAYS):
                    print(f"Timing coverage {index}/{len(DAYS)} calendar days",flush=True)
        groups={year:{str(age):summarize(grouped[(year,age)]) for age in AGES}
                for year in ["all",*(str(y) for y in range(2015,2022))]}
        for year in groups:
            expected=12*sum(d.weekday()<5 and (year=="all" or str(d.year)==year) for d in DAYS)
            require(all(groups[year][str(age)]["slots"]==expected for age in AGES),
                    "Calendar denominator mismatch")
        for age in AGES:
            for key in ("slots","reference_closed","no_prior_endpoint","stale_endpoint","entry_missing",
                        "joint_ready","exit_available","exit_missing","long_gap","no_long_gap"):
                require(groups["all"][str(age)][key]==sum(groups[str(y)][str(age)][key]
                    for y in range(2015,2022)),"Annual reconciliation mismatch")
        require(total_ticks==sum(r.get("ticks",0) for r in archive.rows.values()),"Archive tick total mismatch")
        yearly_gate={str(y):passes(groups[str(y)]["10"]) for y in range(2015,2022)}
        status="timing_gate_pass" if all(yearly_gate.values()) else "inconclusive"
        report={"status":status,"source_attempt":SOURCE_ID,"attempt":attempt,"ticks":total_ticks,
                "primary_age_seconds":10,"yearly_gate":yearly_gate,"groups":groups,
                "plan_sha256":digest(PLAN),"manifest_sha256":digest(SOURCE/"manifest.json"),
                "code_sha256":ledger.code_hash(),"slots_sha256":digest(slots_path),
                "elapsed_seconds":time.monotonic()-started,
                "trading_suitability":"inconclusive",
                "limitations":"Provisional reference calendar; timestamp proxies only; no actual fills, stops, price returns or P&L. Gap flag conditional on observed exit."}
        write_json(path,report)
        ledger.finish(attempt,"completed" if status=="timing_gate_pass" else "inconclusive",
                      {"status":status,"report_sha256":digest(path),"slots_sha256":report["slots_sha256"],
                       "yearly_gate":yearly_gate,"trading_suitability":"inconclusive"})
    except BaseException as exc:
        write_json(path,{"status":"error","detail":str(exc)})
        ledger.finish(attempt,"error",{"report_sha256":digest(path),"error_type":type(exc).__name__})
        raise
    print(json.dumps({**report,"report":str(path),"report_sha256":digest(path)},indent=2))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--confirm-authorized",action="store_true")
    args=p.parse_args()
    if not args.confirm_authorized:
        p.error("Confirm applicable private data-use authorization")
    run()


if __name__=="__main__":
    main()
