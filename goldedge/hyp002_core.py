"""HYP-002 fixed specifications; synthetic-callable only, no historical CLI."""
from dataclasses import dataclass
from decimal import Decimal
from hashlib import sha256
from math import log, isfinite
from bisect import bisect_left
from datetime import timedelta
from .execution import Order, Quote, Replay, check
from .qa_sessions import schedule
from .qa_clock import reference_label
from .hyp_cov002 import HOLD, WINDOW, decision_times

ARMS=("reversal","continuation","long","placebo")
INITIAL=100000.
LOTS=.10
CONTRACT=100.
AGE=10000


@dataclass(frozen=True)
class Scenario:
    spread_multiplier:int
    latency_ms:int
    slippage:float
    fee:float


SCENARIOS={"base":Scenario(1,250,.05,3.5),
           "stress":Scenario(2,500,.10,7.)}


def reference_closed(day,dt):
    intervals=schedule(day)
    return any(reference_label(dt+timedelta(minutes=m),intervals)!="open_reference"
               for m in range(-30,33))


def signal(t,prior_start,prior_end,closed=False):
    """Only explicitly supplied strict-prior quotes; no future execution eligibility."""
    row={"decision_ms":t,"reason":"reference_closed","start_quote_ms":None,
         "end_quote_ms":None,"return_bps":None,"spread_bps":None,"directions":{}}
    if closed:
        return row
    if prior_start is not None:
        check(prior_start.ts<t-HOLD,"Noncausal start observation")
        row["start_quote_ms"]=prior_start.ts
    if prior_end is not None:
        check(prior_end.ts<t,"Noncausal end observation")
        row["end_quote_ms"]=prior_end.ts
    if prior_start is None or prior_end is None:
        row["reason"]="no_prior_endpoint"
        return row
    if t-HOLD-prior_start.ts>AGE or t-prior_end.ts>AGE:
        row["reason"]="stale_endpoint"
        return row
    a=(prior_start.bid+prior_start.ask)/2
    b=(prior_end.bid+prior_end.ask)/2
    r=10000*log(b/a)
    s=10000*(prior_end.ask-prior_end.bid)/b
    check(isfinite(r) and isfinite(s) and s>=0,"Invalid signal arithmetic")
    row.update(return_bps=r,spread_bps=s,reason="no_signal")
    if r!=0 and abs(r)>=3*s:
        d=1 if r>0 else -1
        p=1 if sha256(f"HYP-002:4317:{t}".encode("ascii")).digest()[0]%2==0 else -1
        row.update(reason="signal",directions=dict(zip(ARMS,(-d,d,1,p))))
    return row


def day_signals(day,quotes):
    """One UTC day's verified ordered quotes. Calendar slots independent of future ticks."""
    stamps=[q.ts for q in quotes]
    check(all(a<b for a,b in zip(stamps,stamps[1:])),"Nonchronological signal input")
    for dt in decision_times(day):
        t=int(dt.timestamp())*1000
        i=bisect_left(stamps,t-HOLD)-1
        j=bisect_left(stamps,t)-1
        yield signal(t,quotes[i] if i>=0 else None,quotes[j] if j>=0 else None,
                     reference_closed(day,dt))


def scenario_quote(q,scenario):
    if scenario.spread_multiplier==1:
        return q
    # Decimal arithmetic before conversion avoids binary cent-boundary artifacts.
    bid,ask=Decimal(str(q.bid)),Decimal(str(q.ask))
    mid=(bid+ask)/2
    half=(ask-bid)*scenario.spread_multiplier/2
    return Quote(q.ts,float(mid-half),float(mid+half))


def make_order(t,direction,scenario):
    return Order(t,direction,LOTS,CONTRACT,HOLD,scenario.latency_ms,
                 scenario.latency_ms,WINDOW,scenario.slippage,scenario.fee,
                 tick_size=.01)


class MatchedOrders:
    """A single simultaneous signal opportunity, all four arms, one scenario.

    All orders have identical timing and no stops. Use chronological step calls;
    callers retain open orders across dates and flag overlaps. No forced close.
    """
    def __init__(self,row,scenario):
        check(row["reason"]=="signal" and set(row["directions"])==set(ARMS),"Invalid signal")
        self.decision_ms=row["decision_ms"]
        self.scenario=scenario
        self.replays={a:Replay(make_order(self.decision_ms,row["directions"][a],scenario)) for a in ARMS}
        self.last_ts=None
        self.long_gap=False

    def step(self,q):
        check(self.last_ts is None or q.ts>self.last_ts,"Nonchronological matched quotes")
        if self.last_ts is not None and q.ts-self.last_ts>60000:
            self.long_gap=True
        self.last_ts=q.ts
        adjusted=scenario_quote(q,self.scenario)
        for r in self.replays.values():
            r.step(adjusted)

    def snapshot(self,t):
        rows={a:r.snapshot(t) for a,r in self.replays.items()}
        clocks={(s["status"],None if s["entry"] is None else s["entry"][0],
                 None if s["exit"] is None else s["exit"][0]) for s in rows.values()}
        check(len(clocks)==1,"Unmatched arm clocks")
        for a,s in rows.items():
            r=self.replays[a]
            s["direction"]=r.order.direction
            s["commission_usd"]=2*r.fee if s["status"]=="closed" else None
            s["gross_usd"]=(s["net_closed_pnl"]+2*r.fee) if s["status"]=="closed" else None
        return {"decision_ms":self.decision_ms,"status":next(iter(clocks))[0],
                "long_gap_during_replay":self.long_gap,"arms":rows}
