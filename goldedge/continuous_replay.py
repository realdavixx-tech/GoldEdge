"""BT-001 E2: continuous discovery replay integration, flat-only CLI."""
import argparse
import json
import time
from datetime import date, timedelta
from uuid import uuid4
from . import ledger
from .account_replay import AccountReplay, EntryGuard
from .continuous_full import digest, write_json
from .discovery_replay import DiscoveryArchive, bounds, validate_day, MISSING, BEHAV_ID, SOURCE_ID
from .execution import Order, check
from .replay_records import ReplayRecorder
from .signal_clock import ClockSpec, SignalClock

# Fixed engineering window, no market-dependent selection.
START=date(2019,1,7)
END=date(2019,2,4)
DAY_MS=86400000
INTERVAL=300000


def calendar(start,end):
    validate_day(start)
    validate_day(end-timedelta(days=1))
    check(start<end,"Empty replay calendar")
    return tuple(start+timedelta(days=i) for i in range((end-start).days))


def day_stream(archive,days,inventory):
    """Each validated day is exhausted before loading the next day."""
    for day in days:
        start,end=bounds(day)
        status,expected,quotes=archive.day(day)
        check(status=="saved" or status in MISSING,"Unexpected archive status")
        check(type(expected) is int and expected>=0,"Invalid expected count")
        check((status=="saved")== (expected>0),"Archive status/count mismatch")
        n=0
        last=None
        for q in quotes:
            check(start<=q.ts<end,"Quote outside day")
            check(last is None or q.ts>last,"Nonchronological daily stream")
            last=q.ts
            n+=1
            yield q
        check(n==expected,"Day tick count mismatch")
        inventory.append({"date":str(day),"status":status,"ticks":n})


def flat_continuous(archive,start,end,folder):
    days=calendar(start,end)
    first=bounds(days[0])[0]
    stop=bounds(days[-1])[1]
    inventory=[]
    with ReplayRecorder(folder) as recorder:
        account=AccountReplay(100000.,EntryGuard(1.,1.),recorder=recorder)
        clock=SignalClock(account,ClockSpec(first,stop,INTERVAL,10000,2),
                          Order(0,1,1.,1.,INTERVAL,100,100,1000,0.,0.),
                          lambda history:0,recorder=recorder)
        result=clock.run(day_stream(archive,days,inventory))
        s=result["account"]
        check(len(inventory)==len(days),"Calendar inventory incomplete")
        check(sum(result["decision_counts"].values())==len(days)*288,"Decision count mismatch")
        check(recorder.counts["decisions"]==len(days)*288,"Recorded decisions mismatch")
        check(recorder.counts["equity_marks"]==sum(r["ticks"] for r in inventory),"Tick/mark mismatch")
        check(s["counts"]==dict(submitted=0,accepted=0,rejected=0,expired=0,closed=0)
              and s["active"] is None and s["balance"]==100000.
              and s["observed_liquidation_equity"]==100000.
              and s["max_observed_drawdown"]==0.,"Flat replay invariant failed")
        check(s["as_of_ms"]==stop,"Terminal clock mismatch")
        check(not any((account.events,account.trades,account.equity_curve,clock.decisions)),
              "Unbounded retention unexpectedly enabled")
    files={name:digest(folder/name) for name in
           ("events.jsonl","trades.jsonl","decisions.jsonl","equity_buckets.jsonl")}
    return {"status":"continuous_flat_pass","days":inventory,
            "ticks":sum(r["ticks"] for r in inventory),
            "decisions":recorder.counts["decisions"],"decision_statuses":result["decision_counts"],
            "orders_submitted":0,"recorder_counts":dict(recorder.counts),"account":s,"files":files}


def run():
    started=time.monotonic()
    folder=ledger.ROOT/"local"/"bt-001"/"continuous"/str(uuid4())
    result=flat_continuous(DiscoveryArchive(),START,END,folder)
    result.update(source_attempt=SOURCE_ID,behaviour_attempt=BEHAV_ID,
                  code_sha256=ledger.code_hash(),trading_suitability="inconclusive",
                  elapsed_seconds=time.monotonic()-started)
    path=folder/"report.json"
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
