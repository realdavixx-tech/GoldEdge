"""BOOK-010 complementary range-family signal-frequency screen.

All thresholds are predeclared systematic interpretations, not exact author
rules. No fills, returns, exits, optimization or reserve access.
"""
from argparse import ArgumentParser
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import subprocess

import numpy as np

from . import ledger
from .execution import check
from .price_action_discovery import encode, write_new
from .price_action_discovery_data import (
    INVENTORY_SHA256, QA_SHA256, EXPECTED_TICKS, load_day,
    verify_inventory, weekdays,
)
from .price_action_frequency import Bar, oriented, signal_prices
from .price_action_session import SessionClock

PLAN_ID = "BOOK-010-FREQ-003"
OLD_ID = "BOOK-010-FREQ-002"
OLD_REL = Path("local/research/BOOK-010/frequency-b5522fcb-91a9-4383-bd75-caab3f30f7c1/frequency.json")
OLD_SHA = "329a72bd69edd79bd1aff1bf0985a2dcd9830e85f5f978cbb553497a2c953e78"
FAMILIES = ("BB", "RB", "IRB", "ARB")
ALL = ("DD", "FB", "SB")+FAMILIES
RULES = {
    "event_count":70, "gap_ms":60000, "warmup_bars":100,
    "context_ms":5400000, "block_bars":6, "block_max_width":7,
    "block_min_width":2, "block_contacts":3, "contact_tolerance":1,
    "range_minutes":[15,30,60], "range_min_width":12,
    "range_contact_episodes":2, "range_retreat":3,
    "squeeze_bars":5, "squeeze_near":4, "squeeze_width":7,
    "irb_min_range_width":20, "irb_outer_quarter":0.25,
    "irb_min_room":10, "arb_excursion":5, "arb_retest_tolerance":2,
    "arb_expiry_bars":30, "arb_signal_max_width":7,
    "spread_max_pipettes":10, "entry_break_pips":1,
    "portfolio_separation_ms":300000,
}


def extrema(bars):
    return min(b.low for b in bars), max(b.high for b in bars)


def contacts(bars, direction, level):
    """Count separate contact episodes with a >=3 pip retreat."""
    n=0
    ready=True
    for b in bars:
        high=oriented(b,direction)[1]
        if high<=level-3:
            ready=True
        elif high>=level-1 and ready:
            n+=1
            ready=False
    return n


def block(bars):
    if len(bars)!=6:
        return None
    low,high=extrema(bars)
    if not 2<=high-low<=7:
        return None
    return low,high


def block_side(bars,d,level):
    return sum(oriented(b,d)[1]>=level-1 for b in bars)>=3


def find_range(bars):
    """Longest of three fixed trailing clock windows with two contacts each.

    Absolute boundaries only; no optimizing the window on subsequent moves.
    """
    if len(bars)<12:
        return None
    end=bars[-1].end_ms
    for minutes in (60,30,15):
        cutoff=end-minutes*60000
        if bars[0].start_ms>cutoff:
            continue
        w=[b for b in bars if b.end_ms>=cutoff]
        if len(w)<12:
            continue
        low,high=extrema(w)
        if high-low>=12 and contacts(w,1,high)>=2 and contacts(w,-1,-low)>=2:
            return low,high
    return None


def squeeze(bars,d,level):
    if len(bars)<5:
        return False
    tail=bars[-5:]
    highs=[oriented(b,d)[1] for b in tail]
    lows=[oriented(b,d)[2] for b in tail]
    return (sum(h>=level-4 for h in highs)>=4
            and sum(h>=level-1 for h in highs)>=2
            and max(highs)-min(lows)<=7
            and sum(b>=a for a,b in zip(lows,lows[1:]))>=3)


@dataclass
class Breakout:
    direction:int
    boundary:int
    born:int
    extreme:int
    excursion_bar:int|None=None
    retest:bool=False


def crossing(prices,d,level,opposite):
    """First raw crossing after closed-bar candidate, unless invalidated."""
    for j,p in enumerate(prices):
        q=int(p)*d
        if q<=opposite:
            return None
        if q>=level:
            return j
    return None


class RangeScanner:
    def __init__(self,clock):
        self.clock=clock
        self.bars=[]
        self.events=[]
        self.counts=Counter()
        self.ready=False
        self.breakouts={}
        self.last={}  # avoid repeated identical barrier labels within 6 bars

    def close(self,b):
        self.bars.append(b)

    def emit(self,family,d,j,ts,spread,mask,level):
        i=len(self.bars)
        key=(family,d,level)
        if i-self.last.get(key,-100)<=6:
            self.counts[family+"_duplicate"]+=1
            return
        self.last[key]=i
        self.counts[family+"_crossings_all_clock"]+=1
        if not mask[j]:
            return
        self.counts[family+"_in_window"]+=1
        if spread[j]>10:
            self.counts[family+"_spread_rejected"]+=1
            return
        self.events.append({"family":family,"ts":int(ts[j]),"direction":d,
                            "spread_pipettes":int(spread[j]),"level_pips":level})

    def observe(self,ts,prices,spread):
        if not len(prices) or len(self.bars)<100:
            return
        bars=self.bars
        i=len(bars)
        mask=((ts>=self.clock.entry_start_ms)&(ts<self.clock.entry_end_ms)
              &(ts-bars[0].start_ms>=5400000))
        self.ready |= bool(mask.any())
        box=block(bars[-6:])
        rng=find_range(bars[:-6])
        candidates=[]
        if box:
            low,high=box
            ref=bars[-16:-6]
            compressed=median(b.high-b.low for b in bars[-6:])<=median(
                b.high-b.low for b in ref)
            if compressed:
                for d in (1,-1):
                    edge,opp=(high,low) if d==1 else (-low,-high)
                    if block_side(bars[-6:],d,edge):
                        candidates.append(("BB",d,edge+1,opp,edge))
                        if rng:
                            rl,rh=rng
                            width=rh-rl
                            # Inside-range bounce variant only; enough
                            # room toward opposite barrier. Midrange
                            # compression remains represented by BB.
                            near=(low<=rl+width*.25 if d==1
                                  else high>=rh-width*.25)
                            room=(rh-high-1 if d==1 else low-rl-1)
                            if width>=20 and near and room>=10 and rl<=low<=high<=rh:
                                candidates.append(("IRB",d,edge+1,opp,edge))
        if rng:
            rl,rh=rng
            for d in (1,-1):
                edge,opp=(rh,rl) if d==1 else (-rl,-rh)
                # The last six completed bars cannot already have
                # exceeded the frozen range barrier or opposite edge.
                if all(oriented(b,d)[1]<=edge and oriented(b,d)[2]>=opp
                       for b in bars[-6:]):
                    j=crossing(prices,d,edge+1,opp)
                    if mask.any():
                        self.counts["range_bar_evaluations"]+=1
                        self.counts["RB_armed_bar_evaluations"]+=int(squeeze(bars,d,edge))
                    if j is not None:
                        if squeeze(bars,d,edge):
                            self.emit("RB",d,j,ts,spread,mask,edge)
                        # ARB can follow a range break without a squeeze.
                        # Start at the actual crossing, not the later high.
                        old=self.breakouts.get(d)
                        if old is None or old.boundary!=edge:
                            self.breakouts[d]=Breakout(d,edge,i,int(prices[j])*d)
                            if not self._advance(self.breakouts[d],prices[j+1:],i):
                                del self.breakouts[d]
        for family,d,trigger,opp,edge in candidates:
            self.counts[family+"_armed_bar_evaluations"]+=int(mask.any())
            j=crossing(prices,d,trigger,opp)
            if j is not None:
                self.emit(family,d,j,ts,spread,mask,edge)
        # ARB must have a prior outward excursion, a completed
        # retest signal bar, and a later quote crossing its extreme.
        for d,state in list(self.breakouts.items()):
            if i==state.born:
                continue
            if i-state.born>30:
                del self.breakouts[d]
                continue
            b=bars[-1]
            _,hi,lo,cl=oriented(b,d)
            if lo<state.boundary-2:
                del self.breakouts[d]
                continue
            # The entire retest bar must follow the bar in which the
            # excursion was observed. Do not infer the order of its extremes.
            if (state.excursion_bar is not None and state.excursion_bar<i-1
                    and lo<=state.boundary+2 and cl>=state.boundary-2):
                state.retest=True
            if state.retest and b.high-b.low<=7 and lo<=state.boundary+2:
                self.counts["ARB_armed_bar_evaluations"]+=int(mask.any())
                j=crossing(prices,d,hi+1,state.boundary-3)
                if j is not None:
                    self.emit("ARB",d,j,ts,spread,mask,state.boundary)
                    del self.breakouts[d]
                    continue
            if not self._advance(state,prices,i):
                del self.breakouts[d]

    @staticmethod
    def _advance(state,prices,bar_index):
        for p in prices:
            q=int(p)*state.direction
            if q<state.boundary-2:
                return False
            state.extreme=max(state.extreme,q)
            if state.excursion_bar is None and state.extreme-state.boundary>=5:
                state.excursion_bar=bar_index
        return True


def scan(day,quotes):
    clock=SessionClock.london_discovery(day)
    events=[]
    counts=Counter()
    ready=False
    if quotes:
        ts=np.fromiter((q.ts for q in quotes),dtype=np.int64)
        price,spread=signal_prices([q.bid for q in quotes],[q.ask for q in quotes])
        boundaries=np.r_[0,np.flatnonzero(np.diff(ts)>60000)+1,len(ts)]
        for a,b in zip(boundaries[:-1],boundaries[1:]):
            s=RangeScanner(clock)
            for x in range(int(a),int(b),70):
                y=min(x+70,int(b))
                s.observe(ts[x:y],price[x:y],spread[x:y])
                if y-x==70:
                    p=price[x:y]
                    s.close(Bar(int(ts[x]),int(ts[y-1]),int(p[0]),
                                int(p.max()),int(p.min()),int(p[-1])))
            events.extend(s.events)
            counts.update(s.counts)
            ready |= s.ready
    return {"date":day.isoformat(),"raw_events":len(quotes),"ready":ready,
            "signals":sorted(events,key=lambda e:(e["ts"],e["family"],e["direction"])),
            "counts":dict(counts)}


def clustered(events):
    n=0
    last=None
    for e in sorted(events,key=lambda e:(e["ts"],e["family"],e["direction"])):
        if last is None or e["ts"]-last>=300000:
            n+=1
            last=e["ts"]
    return n


def combine(old,new):
    check(old["date"]==new["date"] and old["ready"]==new["ready"]
          and old["raw_events"]==new["raw_events"],"Clock parity mismatch")
    check(all(e["family"] in ALL[:3] for e in old["signals"])
          and all(e["family"] in FAMILIES for e in new["signals"]),"Family mismatch")
    check(clustered(old["signals"])==old["portfolio_opportunities"],
          "Prior clustering mismatch")
    return {**new,"prior_signals":old["signals"],
            "prior_opportunities":old["portfolio_opportunities"],
            "new_opportunities":clustered(new["signals"]),
            "combined_opportunities":clustered(old["signals"]+new["signals"])}


def summarize(rows):
    n=len(rows)
    ready=sum(r["ready"] for r in rows)
    prior=sum(r["prior_opportunities"] for r in rows)
    new=sum(r["new_opportunities"] for r in rows)
    total=sum(r["combined_opportunities"] for r in rows)
    active=sum(r["combined_opportunities"]>0 for r in rows)
    new_active=sum(r["prior_opportunities"]==0 and r["combined_opportunities"]>0 for r in rows)
    counts=Counter(e["family"] for r in rows for e in r["signals"]+r["prior_signals"])
    diagnostics=Counter()
    for r in rows:
        diagnostics.update(r["counts"])
    return {"calendar_days":n,"context_ready_days":ready,
            "labels":{f:counts[f] for f in ALL},"diagnostics":dict(diagnostics),
            "prior_opportunities":prior,"new_only_opportunities":new,
            "combined_opportunities":total,"incremental_opportunities":total-prior,
            "opportunities_per_ready_day":total/ready if ready else None,
            "opportunities_per_calendar_day":total/n if n else None,
            "active_days":active,"newly_active_days":new_active,
            "active_share_ready":active/ready if ready else None,
            "target_ready_met":bool(ready and total>=ready),
            "target_calendar_met":bool(n and total>=n)}


def plan():
    return {"id":PLAN_ID,"kind":"exploratory_signal_frequency",
            "question":"Do four complementary breakout proxies add distinct opportunities to the existing three-family portfolio?",
            "inputs":"Exact existing EURUSD discovery inventory, previous FREQ-002 artifact",
            "method":"Fixed four range-family definitions; raw quote crossings, five-minute chronological union with frozen prior signals; no P&L",
            "decision_rule":">=1 clustered opportunity per eligible day and report calendar-day rate, active-day share and annual stability; not actual fills or profit",
            "rules":RULES,"inventory_sha256":INVENTORY_SHA256,
            "qa_sha256":QA_SHA256,"prior_plan":OLD_ID,"prior_sha256":OLD_SHA,
            "trial_budget":4,"reserved_validation_allowed":False,"live_execution_allowed":False}


def run():
    root=ledger.ROOT.resolve()
    git=lambda *a:subprocess.check_output(["git","-C",str(root),*a],text=True).strip()
    check(git("branch","--show-current")=="main"
          and git("rev-parse","HEAD")==git("rev-parse","origin/main")
          and not git("status","--porcelain"),"Use clean synchronized main")
    db=root/"local"/"registry.sqlite3"
    old=root/OLD_REL
    check(ledger.DB==db and db.is_file() and db.resolve()==db
          and (root/"local").resolve()==root/"local"
          and old.resolve(strict=True)==old,"Canonical private evidence required")
    check(not any(Path(str(db)+s).exists() for s in ("-wal","-shm","-journal")),
          "Registry busy")
    payload=old.read_bytes()
    check(sha256(payload).hexdigest()==OLD_SHA,"Prior report hash mismatch")
    previous=json.loads(payload)
    check(previous["plan"]["id"]==OLD_ID,"Prior plan mismatch")
    rows_old=previous["daily"]
    dates=list(weekdays())
    check([r["date"] for r in rows_old]==[d.isoformat() for d in dates]
          and sum(r["portfolio_opportunities"] for r in rows_old)==1398,
          "Prior day ledger mismatch")
    lock=root/"local"/"book010-discovery.lock"
    with lock.open("x") as f:
        f.write(PLAN_ID)
    attempt=None
    try:
        spec=plan()
        ledger.register(spec,db=db)
        attempt=ledger.start(PLAN_ID,{"commit":git("rev-parse","HEAD"),
            "plan_sha256":sha256(encode(spec).encode()).hexdigest(),
            "scope":"frequency only"},db=db,once=True)
        out=old.parent.parent/("frequency-"+attempt)
        out.mkdir(exist_ok=False)
        entries={e.day:e for e in verify_inventory(root)}
        rows=[]
        for day,prior in zip(dates,rows_old):
            new=scan(day,load_day(root,entries[day]) if day in entries else ())
            rows.append(combine(prior,new))
            if len(rows)%200==0:
                print(f"Scanned {len(rows)}/1827 days",flush=True)
        check(sum(r["raw_events"] for r in rows)==EXPECTED_TICKS,"Input count mismatch")
        report={"plan":spec,"aggregate":summarize(rows),
                "annual":{str(y):summarize([r for r in rows if r["date"].startswith(str(y))])
                          for y in range(2015,2022)},
                "daily":rows,"scope":"signal counts only; no fills, outcomes or P&L"}
        digest=write_new(out/"frequency.json",report)
        check(sha256((out/"frequency.json").read_bytes()).hexdigest()==digest,"Report hash mismatch")
        ledger.finish(attempt,"completed",{"artifact":str((out/"frequency.json").relative_to(root)),
            "sha256":digest,"aggregate":report["aggregate"]},db=db)
    except BaseException as exc:
        if attempt:
            ledger.finish(attempt,"error",{"error":type(exc).__name__,"retry_allowed":False},db=db)
        raise
    finally:
        lock.unlink()
    print(json.dumps({k:report[k] for k in ("aggregate","annual")},indent=2))
    print("Report:",out/"frequency.json")
    print("SHA256:",digest)


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--run",action="store_true",help="Approve and execute frequency-only screen")
    args=parser.parse_args()
    if args.run:
        run()
    else:
        print(json.dumps(plan(),indent=2))


if __name__=="__main__":
    main()
