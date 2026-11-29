"""Experimental exact grid arithmetic for HYP-002's fixed cent/slip scenarios.

No archive or registry access. Not a generic tick-size engine. Fast paths
require a round-trip equality on the decimal grid and a conservative bound.
Off-grid prices use the existing Decimal implementation without rounding
the input onto a grid. Default Decimal context required as in fast_replay.
"""
import math
from .execution import Quote, check
from .hyp002_core import ARMS, make_order
from .fast_replay import (CachedReplay, FastMatchedOrders, FastScenarioRun,
                          rounded_price, widened_prices)

SCALE=2000
MAX_PRICE=1000000.
CENT=20


def units(price):
    # Under the bound, the decimal grid is much wider than a float ULP.
    # Equality to n/2000 implies the same shortest decimal representation
    # as that exact terminating decimal on this grid.
    if not math.isfinite(price) or not 0<price<=MAX_PRICE:
        return None
    n=round(price*SCALE)
    return n if price==n/SCALE else None


def grid_price(raw,side,slippage,tick_size):
    n=units(raw)
    if n is None or tick_size!=.01 or slippage not in (.05,.10) or side not in (-1,1):
        return rounded_price(raw,side,slippage,tick_size)
    shift=100 if slippage==.05 else 200
    value=n+side*shift
    cents=-((-value)//CENT) if side==1 else value//CENT
    return cents/100


def grid_widen(bid,ask,multiplier):
    b,a=units(bid),units(ask)
    if b is None or a is None or multiplier!=2 or (a-b)%2:
        return widened_prices(bid,ask,multiplier)
    # Exact half-spread arithmetic in units of 0.0005.
    half=(a-b)//2
    return (b-half)/SCALE,(a+half)/SCALE


class GridReplay(CachedReplay):
    def side_price(self,q,side):
        o=self.order
        raw=q.ask if side==1 else q.bid
        if o.tick_size is None:
            return super().side_price(q,side)
        return grid_price(raw,side,o.slippage_price,o.tick_size)


class GridMatchedOrders(FastMatchedOrders):
    def __init__(self,row,scenario):
        check(row["reason"]=="signal" and set(row["directions"])==set(ARMS),"Invalid signal")
        self.decision_ms=row["decision_ms"]
        self.scenario=scenario
        self.unique={}
        self.replays={}
        for a in ARMS:
            d=row["directions"][a]
            if d not in self.unique:
                o=make_order(self.decision_ms,d,scenario)
                check(o.stop_distance is None,"Shared engine requires no stops")
                self.unique[d]=GridReplay(o)
            self.replays[a]=self.unique[d]
        self.last_ts=None
        self.long_gap=False

    def step(self,q):
        check(self.last_ts is None or q.ts>self.last_ts,"Nonchronological matched quotes")
        if self.last_ts is not None and q.ts-self.last_ts>60000:
            self.long_gap=True
        self.last_ts=q.ts
        adjusted=q
        if self.scenario.spread_multiplier!=1:
            b,a=grid_widen(q.bid,q.ask,self.scenario.spread_multiplier)
            adjusted=Quote(q.ts,b,a)
        for r in self.unique.values():
            r.step(adjusted)


class GridScenarioRun(FastScenarioRun):
    def submit(self,row):
        t=row["decision_ms"]
        self.advance(t)
        self.counts[row["reason"]]+=1
        if row["reason"]!="signal":
            return
        if self.active is not None:
            self.issue("overlapping_signal",t)
            self.counts["overlap"]+=1
            return
        self.active=GridMatchedOrders(row,self.scenario)
        self.active_row=row
        self.entry_day=None
