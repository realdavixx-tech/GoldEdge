"""Synthetic-only single-order replay. No market loader, broker adapter or FTMO approval."""
from dataclasses import dataclass
import math
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR


def check(condition,message):
    if not condition:
        raise ValueError(message)


@dataclass(frozen=True)
class Quote:
    ts: int
    bid: float
    ask: float
    def __post_init__(self):
        check(type(self.ts) is int and self.ts>=0,"Invalid millisecond timestamp")
        check(math.isfinite(self.bid) and math.isfinite(self.ask) and 0<self.bid<=self.ask,"Invalid quote")


@dataclass(frozen=True)
class Order:
    decision_ms: int
    direction: int
    lots: float
    contract_size: float
    hold_ms: int
    entry_latency_ms: int
    exit_latency_ms: int
    entry_window_ms: int
    slippage_price: float
    commission_per_lot_side: float
    stop_distance: float | None = None
    tick_size: float | None = None
    def __post_init__(self):
        check(self.direction in (-1,1),"Direction must be -1 or +1")
        for n in ("decision_ms","hold_ms","entry_latency_ms","exit_latency_ms","entry_window_ms"):
            v=getattr(self,n)
            check(type(v) is int and v>=0,"Invalid "+n)
        check(self.hold_ms>0 and self.entry_window_ms>0,"Positive holding and entry window required")
        for n in ("lots","contract_size","slippage_price","commission_per_lot_side"):
            v=getattr(self,n)
            check(math.isfinite(v) and v>=0,"Invalid "+n)
        check(self.lots>0 and self.contract_size>0,"Positive size required")
        if self.tick_size is not None:
            check(math.isfinite(self.tick_size) and self.tick_size>0,"Invalid tick size")
        if self.stop_distance is not None:
            check(math.isfinite(self.stop_distance) and self.stop_distance>0,"Invalid stop distance")


class Replay:
    """Process strictly increasing quote timestamps, one order, no lookahead.

    Time units milliseconds. Price P&L in quote currency, fixed base quantity.
    Commission in same currency; optional adverse tick rounding; no FX conversion, margin, swaps or lot rounding.
    """
    def __init__(self,order):
        self.order=order
        self.entry_ready=order.decision_ms+order.entry_latency_ms
        self.deadline=self.entry_ready+order.entry_window_ms
        self.quantity=order.lots*order.contract_size
        self.fee=order.lots*order.commission_per_lot_side
        self.last_ts=None
        self.entry=None
        self.exit=None
        self.exit_request=None
        self.reason=None
        self.expired=False
        self.last_mark=None
        self.trough=0.
        self.events=[]

    def event(self,kind,ts,**fields):
        self.events.append({"kind":kind,"ts":ts,**fields})

    def side_price(self,q,side):
        o=self.order
        raw=q.ask if side==1 else q.bid
        if o.tick_size is None:
            return raw+side*o.slippage_price
        tick=Decimal(str(o.tick_size))
        price=Decimal(str(raw))+side*Decimal(str(o.slippage_price))
        return float((price/tick).to_integral_value(rounding=ROUND_CEILING if side==1 else ROUND_FLOOR)*tick)

    def exit_price(self,q):
        o=self.order
        price=self.side_price(q,-o.direction)
        check(math.isfinite(price) and price>0,"Invalid exit fill price")
        return price

    def net(self,price):
        return self.order.direction*(price-self.entry[1])*self.quantity-2*self.fee

    def step(self,q):
        check(self.last_ts is None or q.ts>self.last_ts,"Quotes must be strictly chronological")
        self.last_ts=q.ts
        o=self.order
        if self.expired or self.exit is not None:
            return
        if self.entry is None:
            if q.ts>self.deadline:
                self.expired=True
                self.event("entry_expired",self.deadline)
                return
            if q.ts<=o.decision_ms or q.ts<self.entry_ready:
                return
            price=self.side_price(q,o.direction)
            check(math.isfinite(price) and price>0,"Invalid entry fill price")
            self.entry=(q.ts,price)
            self.event("entry_fill",q.ts,price=price,bid=q.bid,ask=q.ask)
        # Conservative hypothetical liquidation, including both commissions and adverse slip.
        px=self.exit_price(q)
        self.last_mark=self.net(px)
        self.trough=min(self.trough,self.last_mark)
        scheduled=self.entry[0]+o.hold_ms
        if self.exit_request is None:
            if q.ts>=scheduled:
                self.exit_request=scheduled
                self.reason="scheduled"
                self.event("exit_request",scheduled,reason=self.reason)
            elif o.stop_distance is not None:
                quote_side=q.bid if o.direction==1 else q.ask
                if o.direction*(quote_side-self.entry[1])<=-o.stop_distance:
                    self.exit_request=q.ts
                    self.reason="stop_observed"
                    self.event("exit_request",q.ts,reason=self.reason)
        if self.exit_request is not None and q.ts>self.exit_request and q.ts>=self.exit_request+o.exit_latency_ms:
            self.exit=(q.ts,px)
            self.event("exit_fill",q.ts,price=px,bid=q.bid,ask=q.ask,reason=self.reason)

    def snapshot(self,as_of_ms):
        """Pure as-of snapshot, never converts missing exits into closed trades."""
        check(type(as_of_ms) is int and as_of_ms>=self.order.decision_ms,"Invalid as-of time")
        check(self.last_ts is None or as_of_ms>=self.last_ts,"Cannot rewind replay")
        if self.exit is not None:
            status="closed"
        elif self.entry is not None:
            status="open_unresolved"
        elif self.expired or as_of_ms>=self.deadline:
            status="entry_expired"
        else:
            status="entry_pending"
        request=self.exit_request
        reason=self.reason
        if self.entry is not None and request is None and as_of_ms>=self.entry[0]+self.order.hold_ms:
            request=self.entry[0]+self.order.hold_ms
            reason="scheduled"
        return {"status":status,"entry":self.entry,"exit":self.exit,
                "exit_request_ms":request,"exit_reason":reason,
                "exit_wait_ms":self.exit[0]-request if self.exit is not None else None,
                "net_closed_pnl":self.net(self.exit[1]) if self.exit is not None else None,
                "last_observed_liquidation_pnl":self.last_mark,"observed_liquidation_trough":self.trough,
                "events":[dict(x) for x in self.events]}
