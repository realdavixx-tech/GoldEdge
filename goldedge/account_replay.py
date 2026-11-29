"""Synthetic account orchestration, one instrument and one active order.

All cash amounts use the instrument's quote currency. Observed liquidation
equity is conservative, not broker-reported equity or a continuous loss bound.
"""
from dataclasses import dataclass
import math
from .execution import Replay, check


@dataclass(frozen=True)
class EntryGuard:
    max_lots: float
    equity_floor: float
    def __post_init__(self):
        check(math.isfinite(self.max_lots) and self.max_lots>0,"Invalid lot cap")
        check(math.isfinite(self.equity_floor) and self.equity_floor>=0,"Invalid equity floor")


class AccountReplay:
    """Explicit event clock. At equal timestamps, quote precedes decision.
    
    Caller must deliver all quotes in order; advance() certifies no further
    quotes through the specified time. A guard breach blocks new entries,
    but does not pretend to liquidate an existing position.
    """
    def __init__(self,initial_balance,guard,*,recorder=None):
        check(math.isfinite(initial_balance) and initial_balance>0,"Invalid initial balance")
        check(guard.equity_floor<initial_balance,"Initial equity must exceed floor")
        self.initial_balance=initial_balance
        self.guard=guard
        self.balance=initial_balance
        self.equity=initial_balance
        self.peak=initial_balance
        self.trough=initial_balance
        self.max_drawdown=0.
        self.breached=False
        self.clock=None
        self.last_quote_ts=None
        self.active=None
        self.active_id=None
        self.next_id=1
        self.recorder=recorder
        self.events=[]
        self.trades=[]
        self.equity_curve=[]
        self.counts={"submitted":0,"accepted":0,"rejected":0,"expired":0,"closed":0}

    def _clock(self,ts):
        check(type(ts) is int and ts>=0,"Invalid event time")
        check(self.clock is None or ts>=self.clock,"Cannot rewind account")
        self.clock=ts

    def _record(self,channel,row):
        if self.recorder is None:
            getattr(self,channel).append(row)
        else:
            self.recorder.write(channel,row)

    def _event(self,kind,**fields):
        self._record("events",{"kind":kind,"observed_ms":self.clock,**fields})

    def _mark(self,equity):
        check(math.isfinite(equity),"Invalid account equity")
        self.equity=equity
        self.peak=max(self.peak,equity)
        self.trough=min(self.trough,equity)
        self.max_drawdown=max(self.max_drawdown,self.peak-equity)
        if equity<=self.guard.equity_floor and not self.breached:
            self.breached=True
            self._event("equity_guard_latched",equity=equity)
        self._record("equity_curve",{"ts":self.clock,"balance":self.balance,"equity":equity,
                                  "drawdown":self.peak-equity})

    def _settle(self):
        r=self.active
        if r is None:
            return
        s=r.snapshot(self.clock)
        if s["status"]=="entry_expired":
            self.counts["expired"]+=1
            self._event("order_expired",order_id=self.active_id,deadline_ms=r.deadline)
        elif s["status"]=="closed":
            self.balance+=s["net_closed_pnl"]
            self.counts["closed"]+=1
            self._record("trades",{"order_id":self.active_id,**s})
            self._event("trade_closed",order_id=self.active_id,pnl=s["net_closed_pnl"])
        else:
            return
        self.active=None
        self.active_id=None
        self._mark(self.balance)

    def advance(self,ts):
        """Advance through ts with no additional quote at or before ts."""
        self._clock(ts)
        self._settle()

    def submit(self,order):
        self.advance(order.decision_ms)
        oid=self.next_id
        self.next_id+=1
        self.counts["submitted"]+=1
        reason=("guard_latched" if self.breached else
                "lot_cap" if order.lots>self.guard.max_lots else
                "active_order" if self.active is not None else None)
        if reason:
            self.counts["rejected"]+=1
            self._event("order_rejected",order_id=oid,reason=reason)
            return False
        self.active=Replay(order)
        self.active_id=oid
        self.counts["accepted"]+=1
        self._event("order_accepted",order_id=oid,direction=order.direction,lots=order.lots)
        return True

    def quote(self,q):
        # Once a decision/advance at t is processed, a quote at t is too late.
        check(self.clock is None or q.ts>self.clock,"Quote must precede same-time decision/advance")
        check(self.last_quote_ts is None or q.ts>self.last_quote_ts,"Nonchronological quote")
        self._clock(q.ts)
        self.last_quote_ts=q.ts
        r=self.active
        if r is None:
            self._mark(self.balance)
            return
        n=len(r.events)
        r.step(q)
        for ev in r.events[n:]:
            self._event("execution",order_id=self.active_id,execution_event=dict(ev))
        if r.exit is not None or r.expired:
            self._settle()
        elif r.entry is not None:
            self._mark(self.balance+r.last_mark)
        else:
            self._mark(self.balance)

    def snapshot(self):
        """Current observed state. Missing future quotes never imply flat exposure."""
        active=self.active.snapshot(self.clock) if self.active is not None else None
        if active is not None:
            active={"order_id":self.active_id,**active}
        check(self.counts["submitted"]==self.counts["accepted"]+self.counts["rejected"],
              "Submission accounting mismatch")
        check(self.counts["accepted"]==self.counts["expired"]+self.counts["closed"]+int(active is not None),
              "Accepted order accounting mismatch")
        return {"as_of_ms":self.clock,"balance":self.balance,
                "observed_liquidation_equity":self.equity,
                "observed_floating_pnl":self.equity-self.balance,
                "last_quote_ms":self.last_quote_ts,"peak":self.peak,"trough":self.trough,
                "max_observed_drawdown":self.max_drawdown,"guard_latched":self.breached,
                "active":active,"counts":dict(self.counts)}
