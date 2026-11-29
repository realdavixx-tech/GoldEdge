"""HYP-004 synthetic-callable core; no archive loader or trading CLI."""
from hashlib import sha256
from math import isfinite
from .execution import Order, Replay, check
from .hyp002_core import SCENARIOS, LOTS, CONTRACT, scenario_quote
from .orb_cov import clocks

ARMS=("breakout","long","placebo")


class RangeSignal:
    """Streaming range and one-shot trigger; never consult future quotes."""
    def __init__(self,day):
        (self.start,self.end,self.cutoff,self.noon),self.closed=clocks(day)
        self.last=None
        self.first=None
        self.range_last=None
        self.low=None
        self.high=None
        self.gaps=0
        self.row=None
        self.reason="reference_closed" if self.closed else None

    def finalize_range(self):
        if self.reason is not None:
            return
        if self.first is None:
            self.reason="empty_range"
        elif self.first-self.start>10000 or self.end-self.range_last>10000:
            self.reason="stale_range"
        elif self.gaps:
            self.reason="range_gap"
        elif self.low==self.high:
            self.reason="zero_width"
        else:
            self.reason="range_ready"

    def step(self,q):
        check(self.last is None or q.ts>self.last,"Nonchronological signal quote")
        self.last=q.ts
        if self.closed or self.row is not None or q.ts<self.start:
            return None
        if q.ts<self.end:
            check(self.reason is None,"Range already finalized")
            mid=(q.bid+q.ask)/2
            check(isfinite(mid),"Invalid midpoint")
            if self.first is None:
                self.first=q.ts
                self.low=self.high=mid
            else:
                self.gaps+=int(q.ts-self.range_last>60000)
                self.low=min(self.low,mid)
                self.high=max(self.high,mid)
            self.range_last=q.ts
            return None
        self.finalize_range()
        if self.reason!="range_ready" or q.ts>=self.cutoff:
            return None
        mid=(q.bid+q.ask)/2
        check(isfinite(mid),"Invalid midpoint")
        direction=1 if mid>self.high else -1 if mid<self.low else 0
        if not direction:
            return None
        placebo=1 if sha256(f"HYP-004:4317:{q.ts}".encode("ascii")).digest()[0]%2==0 else -1
        self.row={"decision_ms":q.ts,"reason":"signal","range_high":self.high,
                  "range_low":self.low,"trigger_mid":mid,"cutoff_ms":self.cutoff,
                  "noon_ms":self.noon,"directions":dict(zip(ARMS,(direction,1,placebo)))}
        return self.row.copy()

    def terminal(self,t):
        check(t>=self.cutoff and (self.last is None or t>=self.last),"Invalid terminal clock")
        self.finalize_range()
        return self.row if self.row is not None else {
            "reason":"no_signal" if self.reason=="range_ready" else self.reason,
            "range_high":self.high,"range_low":self.low}


class NoonReplay(Replay):
    """Fixed noon request, exclusive cutoff; reference price/net arithmetic."""
    def __init__(self,order,cutoff,noon):
        super().__init__(order)
        check(order.decision_ms<cutoff<noon and order.stop_distance is None,
              "Invalid absolute clocks or unsupported stop")
        self.cutoff=cutoff
        self.noon=noon
        self.deadline=min(self.deadline,cutoff-1)

    def step(self,q):
        check(self.last_ts is None or q.ts>self.last_ts,"Nonchronological execution quote")
        self.last_ts=q.ts
        if self.expired or self.exit is not None:
            return
        o=self.order
        if self.entry is None:
            if q.ts>self.deadline:
                self.expired=True
                self.event("entry_expired",self.deadline+1)
                return
            if q.ts<=o.decision_ms or q.ts<self.entry_ready:
                return
            price=self.side_price(q,o.direction)
            check(isfinite(price) and price>0,"Invalid entry price")
            self.entry=(q.ts,price)
            self.event("entry_fill",q.ts,price=price,bid=q.bid,ask=q.ask)
        px=self.exit_price(q)
        self.last_mark=self.net(px)
        self.trough=min(self.trough,self.last_mark)
        if self.exit_request is None and q.ts>=self.noon:
            self.exit_request=self.noon
            self.reason="scheduled"
            self.event("exit_request",self.noon,reason=self.reason)
        if self.exit_request is not None and q.ts>self.noon and q.ts>=self.noon+o.exit_latency_ms:
            self.exit=(q.ts,px)
            self.event("exit_fill",q.ts,price=px,bid=q.bid,ask=q.ask,reason=self.reason)

    def snapshot(self,t):
        # Base snapshot computes a hold-relative synthetic request. Override
        # that field, and correct inclusive entry-deadline semantics.
        s=super().snapshot(t)
        if self.entry is None and not self.expired and t<=self.deadline:
            s["status"]="entry_pending"
        if self.entry is not None and self.exit_request is None:
            s["exit_request_ms"]=self.noon if t>=self.noon else None
            s["exit_reason"]="scheduled" if t>=self.noon else None
        return s


class MatchedBreakout:
    def __init__(self,row,scenario):
        check(row["reason"]=="signal" and set(row["directions"])==set(ARMS),"Invalid breakout")
        self.decision_ms=row["decision_ms"]
        self.scenario=scenario
        self.last_ts=None
        self.long_gap=False
        self.replays={}
        for a,d in row["directions"].items():
            o=Order(self.decision_ms,d,LOTS,CONTRACT,1,scenario.latency_ms,
                    scenario.latency_ms,30000,scenario.slippage,scenario.fee,tick_size=.01)
            self.replays[a]=NoonReplay(o,row["cutoff_ms"],row["noon_ms"])

    def step(self,q):
        check(q.ts>=self.decision_ms and (self.last_ts is None or q.ts>self.last_ts),
              "Invalid matched quote clock")
        if self.last_ts is not None and q.ts-self.last_ts>60000:
            self.long_gap=True
        self.last_ts=q.ts
        adjusted=scenario_quote(q,self.scenario)
        for r in self.replays.values():
            r.step(adjusted)

    def snapshot(self,t):
        rows={a:r.snapshot(t) for a,r in self.replays.items()}
        clocks={(v["status"],v["entry"][0] if v["entry"] else None,
                 v["exit"][0] if v["exit"] else None) for v in rows.values()}
        check(len(clocks)==1,"Unmatched arm clocks")
        for a,v in rows.items():
            r=self.replays[a]
            v["direction"]=r.order.direction
            v["commission_usd"]=2*r.fee if v["status"]=="closed" else None
            v["gross_usd"]=v["net_closed_pnl"]+2*r.fee if v["status"]=="closed" else None
        return {"decision_ms":self.decision_ms,"status":next(iter(clocks))[0],
                "long_gap_during_replay":self.long_gap,"arms":rows}
