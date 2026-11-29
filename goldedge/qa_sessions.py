"""DATA-QA-001 coverage diagnostics; no historical schedule presumed complete."""
import json
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta, timezone
from . import ledger
from .continuous_full import DAYS, digest, write_json
from .data_qa import PLAN, SOURCE_ID, require

UTC=timezone.utc
INTEGRITY_ID="247c472b-f3c6-422f-ad07-ed6705c0bd5f"
BASE=ledger.ROOT/"local"/"data-qa-001"/"results"
# Date-specific provider announcements, UTC intervals.
EXCEPTIONS={
    date(2017,1,16):(17,30,23,0),
    date(2018,7,4):(17,0,22,0),
}

def nth_weekday(y,m,w,n):
    d=date(y,m,1)
    return d+timedelta(days=(w-d.weekday())%7+7*(n-1))

def ny_offset(t):
    # US DST rules effective since 2007; valid for discovery years.
    start=datetime.combine(nth_weekday(t.year,3,6,2),time(7),UTC)
    end=datetime.combine(nth_weekday(t.year,11,6,1),time(6),UTC)
    return -4 if start<=t<end else -5

def ny(t):
    return t.astimezone(timezone(timedelta(hours=ny_offset(t))))

def local_to_utc(d,h):
    # Only 13/17/18/midnight endpoints, never ambiguous DST transition hours.
    naive=datetime.combine(d,time(h),UTC)
    options=[naive-timedelta(hours=o) for o in (-4,-5) if ny_offset(naive-timedelta(hours=o))==o]
    require(len(options)==1,"Ambiguous or nonexistent local schedule endpoint")
    return options[0]

def holiday_name(d):
    y=d.year
    last_may=date(y,5,31)
    july=date(y,7,4)
    observed=july+timedelta(days=-1 if july.weekday()==5 else 1 if july.weekday()==6 else 0)
    candidates={
        nth_weekday(y,1,0,3):"MLK Day",
        nth_weekday(y,2,0,3):"Presidents Day",
        last_may-timedelta(days=last_may.weekday()):"Memorial Day",
        observed:"Independence Day observed",
        nth_weekday(y,9,0,1):"Labor Day",
        nth_weekday(y,11,3,4):"Thanksgiving",
    }
    return candidates.get(d)

def schedule(d):
    """Disjoint reference intervals by NY local date, not historical proof."""
    if d.weekday()==5:
        return [(local_to_utc(d,0),local_to_utc(d+timedelta(days=1),0),"regular_weekend_candidate")]
    if d.weekday()==6:
        return [(local_to_utc(d,0),local_to_utc(d,18),"regular_weekend_candidate")]
    end=local_to_utc(d+timedelta(days=1),0) if d.weekday()==4 else local_to_utc(d,18)
    start=local_to_utc(d,17)
    result=[(start,end,"regular_weekend_candidate" if d.weekday()==4 else "regular_settlement_candidate")]
    if d in EXCEPTIONS:
        h,m,eh,em=EXCEPTIONS[d]
        a=datetime.combine(d,time(h,m),UTC)
        b=datetime.combine(d,time(eh,em),UTC)
        result=[(a,b,"dated_provider_schedule"),*((max(b,x),z,k) for x,z,k in result if z>b)]
    elif holiday_name(d):
        result.insert(0,(local_to_utc(d,13),start,"holiday_schedule_candidate"))
    return result

def overlap(a,b,x,y):
    return max(0.,(min(b,y)-max(a,x)).total_seconds())

def classify(a,b):
    require(a.tzinfo is not None and b.tzinfo is not None and b>=a,"Invalid interval")
    parts=Counter()
    daytime=0.
    d=ny(a).date()
    end=ny(b).date()
    while d<=end:
        for x,y,label in schedule(d):
            seconds=overlap(a,b,x,y)
            if seconds:
                parts[label]+=seconds
        if d.weekday()<5:
            daytime+=overlap(a,b,local_to_utc(d,8),local_to_utc(d,16))
        d+=timedelta(days=1)
    total=(b-a).total_seconds()
    residual=max(0.,total-sum(parts.values()))
    return {"from_utc":a.isoformat(),"to_utc":b.isoformat(),"seconds":total,
            "start_ny":ny(a).isoformat(),"start_holiday_candidate":holiday_name(ny(a).date()),
            "reference_schedule_overlap_seconds":dict(parts),
            "outside_reference_schedule_seconds":round(residual,6),
            "weekday_08_16_ny_overlap_seconds":daytime}

def run():
    plan=json.loads(PLAN.read_text(encoding="utf-8"))
    records=list(ledger.history())
    require(any(e["plan"]==plan["id"] and e["spec"]==plan for e in records),"Register first")
    source=BASE/INTEGRITY_ID/"report.json"
    matches=[e for e in records if e["plan"]==plan["id"] and e["attempt"]==INTEGRITY_ID
             and e["status"]=="inconclusive"]
    require(len(matches)==1,"Integrity ledger result missing")
    require(matches[0]["evidence"]["report_sha256"]==digest(source),"Integrity report checksum mismatch")
    data=json.loads(source.read_text(encoding="utf-8"))
    require(data["technical_status"]=="passed" and data["source_attempt"]==SOURCE_ID,"Integrity prerequisite failed")
    require([r["date"] for r in data["days"]]==[str(d) for d in DAYS],"Calendar mismatch")
    attempt=ledger.start(plan["id"],{"stage":"coverage_diagnostics","integrity_attempt":INTEGRITY_ID,
                                     "input_sha256":digest(source),"plan_sha256":digest(PLAN)})
    out=BASE/attempt
    out.mkdir(parents=True)
    path=out/"report.json"
    try:
        gaps=[]
        missing=[]
        by_year=defaultdict(Counter)
        hours=Counter()
        monthly=Counter()
        for day in data["days"]:
            y=day["date"][:4]
            if day["status"]!="saved":
                a=datetime.fromisoformat(day["date"]).replace(tzinfo=UTC)
                missing.append({"date":day["date"],"status":day["status"],
                                **classify(a,a+timedelta(days=1))})
                continue
            by_year[y]["saved_days"]+=1
            for g in day["gaps"]:
                r=classify(datetime.fromisoformat(g["from_utc"]),datetime.fromisoformat(g["to_utc"]))
                require(abs(r["seconds"]-g["seconds"])<1e-6,"Gap length mismatch")
                gaps.append(r)
                hours[ny(datetime.fromisoformat(g["from_utc"])).hour]+=1
                monthly[r["start_ny"][:7]]+=1
                by_year[y]["intraday_gaps"]+=1
                by_year[y]["outside_schedule_seconds"]+=r["outside_reference_schedule_seconds"]
        cross=[classify(datetime.fromisoformat(g["from_utc"]),datetime.fromisoformat(g["to_utc"]))
               for g in data["cross_day_boundaries"]]
        # Include archive edges separately, never count these as observed gaps.
        saved=[r for r in data["days"] if r["status"]=="saved"]
        edges=[classify(datetime(2015,1,1,tzinfo=UTC),datetime.fromisoformat(saved[0]["first_utc"])),
               classify(datetime.fromisoformat(saved[-1]["last_utc"]),datetime(2022,1,1,tzinfo=UTC))]
        require(len(gaps)==data["internal_gaps_over_60s"] and len(missing)==data["missing_days"],"Inventory mismatch")
        residual=sorted(gaps,key=lambda r:r["outside_reference_schedule_seconds"],reverse=True)
        daytime=[r for r in gaps if r["weekday_08_16_ny_overlap_seconds"]>300]
        summary={"stage":"coverage_diagnostics","research_suitability":"inconclusive",
                 "intraday_gaps":len(gaps),"cross_day_boundaries":len(cross),"missing_days":len(missing),
                 "missing_days_with_reference_open_seconds":sum(r["outside_reference_schedule_seconds"]>0 for r in missing),
                 "intraday_gaps_overlapping_reference_schedule":sum(bool(r["reference_schedule_overlap_seconds"]) for r in gaps),
                 "intraday_outside_reference_schedule_seconds":sum(r["outside_reference_schedule_seconds"] for r in gaps),
                 "intraday_weekday_daytime_overlap_over_300s":len(daytime),
                 "yearly":dict(by_year),"ny_start_hour":dict(sorted(hours.items())),
                 "ny_start_month":dict(sorted(monthly.items())),
                 "longest_outside_reference_schedule":residual[:20],
                 "missing_days_with_reference_open": [r for r in missing if r["outside_reference_schedule_seconds"]>0]}
        report={**summary,"intraday_inventory":gaps,"cross_day_inventory":cross,"missing_day_inventory":missing,
                "archive_edge_intervals":edges,
                "limitations":"Reference schedule is provisional; residual is not proven missing data. Holiday model incomplete; no exclusions or trading eligibility. Missing-day and gap inventories overlap; do not add durations."}
        write_json(path,report)
        ledger.finish(attempt,"inconclusive",{"report_sha256":digest(path),"stage":summary["stage"],"research_suitability":"inconclusive"})
    except BaseException as exc:
        write_json(path,{"status":"error","detail":str(exc)})
        ledger.finish(attempt,"error",{"report_sha256":digest(path),"error_type":type(exc).__name__})
        raise
    print(json.dumps({**summary,"report":str(path)},indent=2))

if __name__=="__main__":
    run()
