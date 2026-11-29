"""BEHAV-001: descriptive fixed-clock midpoint returns, never strategy P&L."""
import argparse
import csv
import json
import math
import statistics
import time
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from . import ledger
from .continuous_full import DAYS, digest, write_json
from .data_qa import SOURCE, SOURCE_ID, EXPECTED_TICKS, bind_manifest, require
from .qa_sessions import INTEGRITY_ID, ny, schedule
from .qa_spreads import COVERAGE_ID, checked_report, labels
from .qa_clock import SPREAD_ID, reference_label

PLAN=ledger.ROOT/"experiments"/"behav-001.json"
CLOCK_ID="d274b401-ae17-46b0-a1d1-c3fb1eb69563"
QA_ATTEMPTS=((INTEGRITY_ID,"integrity"),(COVERAGE_ID,"coverage_diagnostics"),
             (SPREAD_ID,"spread_activity"),(CLOCK_ID,"decision_clock"))
HORIZONS=(5,15,30,60)
AGES=(5,10,60)
UTC=timezone.utc


def nearest_rank(sorted_values,p):
    return sorted_values[(p*len(sorted_values)+99)//100-1]


class Distribution:
    def __init__(self):
        self.values=[]
        self.last=None
        self.pairs=0
        self.sx=self.sy=self.sxx=self.syy=self.sxy=0.
    def add(self,day,start,horizon,value):
        require(math.isfinite(value),"Nonfinite return")
        if self.last is not None:
            prev_day,prev_start,x=self.last
            if day==prev_day and start==prev_start+horizon:
                self.pairs+=1
                self.sx+=x
                self.sy+=value
                self.sxx+=x*x
                self.syy+=value*value
                self.sxy+=x*value
        self.last=(day,start,value)
        self.values.append(value)
    def report(self):
        n=len(self.values)
        if not n:
            return {"count":0,"adjacent_pairs":0,"adjacent_pearson":None}
        v=sorted(self.values)
        p=self.pairs
        dx=p*self.sxx-self.sx*self.sx
        dy=p*self.syy-self.sy*self.sy
        corr=(p*self.sxy-self.sx*self.sy)/math.sqrt(dx*dy) if p>=2 and dx>0 and dy>0 else None
        if corr is not None:
            corr=max(-1.,min(1.,corr))
        return {"count":n,"mean":math.fsum(v)/n,"sample_sd":statistics.stdev(v) if n>1 else None,
                "mean_absolute":math.fsum(abs(x) for x in v)/n,"rms":math.sqrt(math.fsum(x*x for x in v)/n),
                "positive_fraction":sum(x>0 for x in v)/n,"negative_fraction":sum(x<0 for x in v)/n,
                "zero_fraction":sum(x==0 for x in v)/n,
                "quantiles":{str(p):nearest_rank(v,p) for p in (1,5,50,95,99)},
                "adjacent_pairs":self.pairs,"adjacent_pearson":corr}


class Group:
    def __init__(self):
        self.counts=Counter()
        self.endpoint=Distribution()
        self.clean=Distribution()
    def add(self,day,start,horizon,reason,value=None,gap=False):
        self.counts[reason]+=1
        if reason=="valid":
            self.endpoint.add(day,start,horizon,value)
            if gap:
                self.counts["long_gap_subset"]+=1
            else:
                self.clean.add(day,start,horizon,value)
    def report(self):
        c=self.counts
        valid=c["valid"]
        excluded=c["midnight_omitted"]
        blocks=sum(n for k,n in c.items() if k not in ("midnight_omitted","long_gap_subset"))
        require(valid==len(self.endpoint.values) and valid-c["long_gap_subset"]==len(self.clean.values),
                "Subset accounting mismatch")
        return {"calendar_aligned_blocks":blocks+excluded,"same_day_blocks":blocks,
                "midnight_omitted":excluded,"reference_open_blocks":blocks-c["reference_closed"],
                "reason_counts":dict(c),"endpoint_valid":self.endpoint.report(),
                "no_long_gap":self.clean.report()}


def endpoint_reason(i,j,stamps,a,b,age):
    if i<0 or j<0:
        return "no_prior_endpoint"
    if a-stamps[i]>age*1000 or b-stamps[j]>age*1000:
        return "stale_endpoint"
    return "valid"


def blocks(day,stamps,mids,gap_ends):
    """Yield all aligned blocks, including explicit omitted midnight blocks."""
    start=datetime.combine(day,datetime.min.time(),UTC)
    origin=int(start.timestamp())*1000
    local=ny(start).date()
    intervals=schedule(local)+schedule(local+timedelta(days=1))
    closed=[0]
    for m in range(1440):
        t=start+timedelta(minutes=m)
        closed.append(closed[-1]+(reference_label(t,intervals)!="open_reference"))
    indices=[bisect_left(stamps,origin+60000*m)-1 for m in range(1440)]
    labs=[labels(start+timedelta(hours=h)) for h in range(24)]
    for h in HORIZONS:
        for m in range(0,1440,h):
            lab=labs[m//60]
            e=m+h
            if e==1440:
                for age in AGES:
                    yield h,m,age,lab,"midnight_omitted",None,False
                continue
            if closed[e+1]-closed[m]:
                for age in AGES:
                    yield h,m,age,lab,"reference_closed",None,False
                continue
            i,j=indices[m],indices[e]
            a,b=origin+m*60000,origin+e*60000
            gap=False
            value=None
            for age in AGES:
                reason=endpoint_reason(i,j,stamps,a,b,age)
                if reason=="valid":
                    if value is None:
                        require(i<=j and stamps[i]<a and stamps[j]<b,"Noncausal endpoints")
                        value=10000*math.log(mids[j]/mids[i])
                        # Gap ending at j is inside the return; gap ending at i is not.
                        gap=bisect_right(gap_ends,j)>bisect_right(gap_ends,i)
                    yield h,m,age,lab,reason,value,gap
                else:
                    yield h,m,age,lab,reason,None,False


def verify_inputs(records):
    reports={stage:checked_report(records,a,stage) for a,stage in QA_ATTEMPTS}
    require(reports["integrity"]["technical_status"]=="passed" and
            reports["integrity"]["source_attempt"]==SOURCE_ID,"Integrity prerequisite failed")
    for stage in ("spread_activity","decision_clock"):
        r=reports[stage]
        require(r["source_attempt"]==SOURCE_ID and r["integrity_attempt"]==INTEGRITY_ID
                and r["coverage_attempt"]==COVERAGE_ID,"QA source mismatch")
    require(reports["decision_clock"]["spread_attempt"]==SPREAD_ID,"Clock provenance mismatch")
    return bind_manifest(SOURCE/"manifest.json",records)


def run():
    import polars as pl
    records=list(ledger.history())
    plan=json.loads(PLAN.read_text(encoding="utf-8"))
    require(any(e["plan"]==plan["id"] and e["spec"]==plan for e in records),"Register BEHAV-001 first")
    rows=verify_inputs(records)
    attempt=ledger.start(plan["id"],{"source_attempt":SOURCE_ID,"qa_attempts":dict((s,a) for a,s in QA_ATTEMPTS),
        "plan_sha256":digest(PLAN),"polars":pl.__version__,"user_attested_authorization":True})
    out=ledger.ROOT/"local"/"behav-001"/"results"/attempt
    out.mkdir(parents=True)
    path=out/"report.json"
    groups=defaultdict(Group)
    started=time.monotonic()
    ticks=0
    try:
        with (out/"daily_coverage.csv").open("w",encoding="utf-8",newline="") as f:
            writer=csv.writer(f)
            writer.writerow(["date","archive_status","horizon","age","midnight_omitted","reference_closed",
                             "no_prior_endpoint","stale_endpoint","valid","long_gap_subset"])
            for idx,(day,row) in enumerate(zip(DAYS,rows),1):
                stamps,mids,gap_ends=[],[],[]
                if row["status"]=="saved":
                    tick=SOURCE/str(day.year)/str(day)/"ticks.parquet"
                    require(digest(tick)==row["files"]["ticks.parquet"],"Tick checksum mismatch")
                    df=pl.read_parquet(tick,columns=["timestamp_utc","bid","ask"])
                    require(df.height==row["ticks"] and dict(df.schema)=={"timestamp_utc":pl.Datetime("ms","UTC"),
                        "bid":pl.Float64,"ask":pl.Float64},"Tick count/schema mismatch")
                    ticks+=df.height
                    stamps=df["timestamp_utc"].cast(pl.Int64).to_list()
                    mids=df.select(((pl.col("bid")+pl.col("ask"))/2).alias("mid"))["mid"].to_list()
                    gap_ends=df.select((pl.col("timestamp_utc").cast(pl.Int64).diff()>60000)
                        .fill_null(False).arg_true().alias("g"))["g"].to_list()
                    del df
                daily=defaultdict(Counter)
                for h,m,age,lab,reason,v,gap in blocks(day,stamps,mids,gap_ends):
                    d=daily[h,age]
                    d[reason]+=1
                    if reason=="valid" and gap:
                        d["long_gap_subset"]+=1
                    for dim,key in (("all","all"),("year",lab["year"]),("ny_hour",lab["ny_hour"]),("session",lab["session"])):
                        groups[h,age,dim,key].add(day,m,h,reason,v,gap)
                for (h,age),d in sorted(daily.items()):
                    require(sum(n for k,n in d.items() if k!="long_gap_subset")==1440//h,"Daily denominator mismatch")
                    writer.writerow([str(day),row["status"],h,age,*(d[k] for k in
                        ("midnight_omitted","reference_closed","no_prior_endpoint","stale_endpoint","valid","long_gap_subset"))])
                if idx%100==0 or idx==len(DAYS):
                    print(f"BEHAV-001 {idx}/{len(DAYS)} calendar days",flush=True)
        require(ticks==EXPECTED_TICKS,"Archive tick total mismatch")
        result={}
        for (h,age,dim,key),g in sorted(groups.items()):
            result.setdefault(str(h),{}).setdefault(str(age),{}).setdefault(dim,{})[key]=g.report()
        for h in HORIZONS:
            for age in AGES:
                dims=result[str(h)][str(age)]
                a=dims["all"]["all"]
                require(a["same_day_blocks"]==len(DAYS)*(1440//h-1) and a["midnight_omitted"]==len(DAYS),
                        "Calendar denominator mismatch")
                for dim,parts in dims.items():
                    for field in ("calendar_aligned_blocks","same_day_blocks","midnight_omitted","reference_open_blocks"):
                        require(sum(r[field] for r in parts.values())==a[field],"Group denominator mismatch")
                    for reason,n in a["reason_counts"].items():
                        require(sum(r["reason_counts"].get(reason,0) for r in parts.values())==n,"Group reason mismatch")
                    for subset in ("endpoint_valid","no_long_gap"):
                        require(sum(r[subset]["count"] for r in parts.values())==a[subset]["count"],"Group subset mismatch")
        report={"stage":"descriptive_market_behaviour","status":"descriptive_completed",
                "trading_suitability":"inconclusive","source_attempt":SOURCE_ID,
                "qa_attempts":dict((s,a) for a,s in QA_ATTEMPTS),"verified_ticks":ticks,
                "calendar_days":len(DAYS),"return_unit":"log basis points","primary_age_seconds":10,
                "groups":result,"daily_coverage_sha256":digest(out/"daily_coverage.csv"),
                "limitations":"Provisional schedule, same-day blocks only, no carry. Gap-free subset uses retrospective observed gaps; not an entry rule. No P&L, significance or strategy approval.",
                "elapsed_seconds":time.monotonic()-started}
        write_json(path,report)
        ledger.finish(attempt,"completed",{"report_sha256":digest(path),"status":report["status"],
                      "trading_suitability":"inconclusive","verified_ticks":ticks})
    except BaseException as exc:
        write_json(path,{"status":"error","detail":str(exc)})
        ledger.finish(attempt,"error",{"report_sha256":digest(path),"error_type":type(exc).__name__})
        raise
    print(json.dumps({"status":report["status"],"trading_suitability":"inconclusive",
        "verified_ticks":ticks,"primary":{str(h):result[str(h)]["10"]["all"]["all"] for h in HORIZONS},
        "elapsed_seconds":report["elapsed_seconds"],"report":str(path)},indent=2))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--confirm-authorized",action="store_true")
    args=p.parse_args()
    if not args.confirm_authorized:
        p.error("Confirm applicable private data-use authorization")
    run()


if __name__=="__main__":
    main()
