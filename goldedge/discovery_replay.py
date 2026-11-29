"""BT-001 Stage D: discovery-only integration, flat-only smoke test."""
import argparse
import hashlib
import io
import json
import time
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from uuid import uuid4
from . import ledger
from .account_replay import AccountReplay, EntryGuard
from .behav import verify_inputs
from .continuous_full import DAYS, digest, write_json
from .data_qa import SOURCE, SOURCE_ID, require
from .execution import Order, Quote
from .signal_clock import ClockSpec, SignalClock

UTC=timezone.utc
DISCOVERY_START=date(2015,1,1)
DISCOVERY_END=date(2022,1,1)
SMOKE_DAYS=tuple(date(2019,1,7)+timedelta(days=i) for i in range(7))
BEHAV_ID="f1a402ad-20b5-4db2-b0f4-e5ce0e2f4717"
MISSING={"weekend_empty_unverified","reviewed_empty","holiday_empty_unverified"}


def validate_day(day):
    require(type(day) is date and DISCOVERY_START<=day<DISCOVERY_END,
            "Requested date outside discovery partition")


def bounds(day):
    validate_day(day)
    start=int(datetime.combine(day,datetime.min.time(),UTC).timestamp())*1000
    return start,start+86400000


def decode_day(day,row,blob):
    """Validate complete immutable file bytes before exposing any quote."""
    import polars as pl
    start,end=bounds(day)
    require(row["date"]==str(day) and row["status"]=="saved","Wrong saved manifest row")
    require(hashlib.sha256(blob).hexdigest()==row["files"]["ticks.parquet"],"Tick checksum mismatch")
    df=pl.read_parquet(io.BytesIO(blob),columns=["timestamp_utc","bid","ask"])
    require(dict(df.schema)=={"timestamp_utc":pl.Datetime("ms","UTC"),
            "bid":pl.Float64,"ask":pl.Float64},"Tick schema mismatch")
    require(df.height==row["ticks"] and df.height>0,"Tick count mismatch")
    t=pl.col("timestamp_utc").cast(pl.Int64)
    b,a=pl.col("bid"),pl.col("ask")
    bad=df.select((t.is_null()|b.is_null()|a.is_null()|(~b.is_finite())|(~a.is_finite())|
                   (b<=0)|(a<b)|(t<start)|(t>=end)|(t.diff()<=0).fill_null(False)).any()).item()
    require(not bad,"Invalid, out-of-day or nonchronological quote")
    return df.select(t.alias("ts"),"bid","ask")


class DiscoveryArchive:
    """Fixed source, no arbitrary path or alternate manifest argument."""
    def __init__(self):
        records=list(ledger.history())
        rows=verify_inputs(records)
        self.rows={date.fromisoformat(r["date"]):r for r in rows}
        require(tuple(self.rows)==DAYS,"Discovery calendar mismatch")
        matches=[e for e in records if e["plan"]=="BEHAV-001" and e["attempt"]==BEHAV_ID
                 and e["status"]=="completed"]
        require(len(matches)==1,"Missing completed behaviour result")
        p=ledger.ROOT/"local"/"behav-001"/"results"/BEHAV_ID/"report.json"
        require(digest(p)==matches[0]["evidence"]["report_sha256"],"Behaviour report checksum mismatch")
        r=json.loads(p.read_text(encoding="utf-8"))
        require(r["source_attempt"]==SOURCE_ID and r["status"]=="descriptive_completed",
                "Behaviour provenance mismatch")

    def day(self,day):
        validate_day(day)
        row=self.rows[day]
        if row["status"] in MISSING:
            return row["status"],0,iter(())
        require(row["status"]=="saved","Unexpected manifest status")
        p=SOURCE/str(day.year)/str(day)/"ticks.parquet"
        frame=decode_day(day,row,p.read_bytes())
        return "saved",frame.height,(Quote(t,b,a) for t,b,a in frame.iter_rows())


def flat_smoke(day,quotes,expected_count):
    """Fixed flat callback; no orders or historical strategy P&L."""
    start,end=bounds(day)
    account=AccountReplay(100000.,EntryGuard(1.,1.))
    clock=SignalClock(account,ClockSpec(start,end,300000,10000,2),
                      Order(0,1,1.,1.,300000,100,100,1000,0.,0.),
                      lambda history:0)
    n=0
    def counted():
        nonlocal n
        for q in quotes:
            require(start<=q.ts<end,"Quote outside requested day")
            n+=1
            yield q
    result=clock.run(counted())
    require(n==expected_count,"Replay quote count mismatch")
    s=result["account"]
    require(s["counts"]==dict(submitted=0,accepted=0,rejected=0,expired=0,closed=0)
            and s["active"] is None and s["balance"]==100000.
            and s["observed_liquidation_equity"]==100000.,
            "Flat-only invariant failed")
    decisions=result["decisions"]
    require(len(decisions)==288,"Decision denominator mismatch")
    require(all(r["quote_ts"] is None or r["quote_ts"]<r["decision_ms"] for r in decisions),
            "Noncausal signal observation")
    require(s["as_of_ms"]==end,"Terminal clock mismatch")
    return {"date":str(day),"ticks":n,"decisions":len(decisions),
            "decision_statuses":dict(Counter(r["status"] for r in decisions)),
            "orders_submitted":0,"first_decision_ms":start,"terminal_ms":end}


def run():
    start=time.monotonic()
    archive=DiscoveryArchive()
    out=ledger.ROOT/"local"/"bt-001"/"smoke"/str(uuid4())
    out.mkdir(parents=True)
    rows=[]
    for day in SMOKE_DAYS:
        status,n,quotes=archive.day(day)
        r=flat_smoke(day,quotes,n)
        r["archive_status"]=status
        rows.append(r)
        print(str(day),status,n,flush=True)
    result={"status":"flat_integration_pass","source_attempt":SOURCE_ID,
            "behaviour_attempt":BEHAV_ID,"code_sha256":ledger.code_hash(),
            "days":rows,"ticks":sum(r["ticks"] for r in rows),
            "decisions":sum(r["decisions"] for r in rows),"orders_submitted":0,
            "trading_suitability":"inconclusive","elapsed_seconds":time.monotonic()-start}
    path=out/"report.json"
    write_json(path,result)
    print(json.dumps({**result,"report":str(path),"report_sha256":digest(path)},indent=2))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--confirm-authorized",action="store_true")
    args=p.parse_args()
    if not args.confirm_authorized:
        p.error("Confirm applicable private data-use authorization")
    run()


if __name__=="__main__":
    main()
