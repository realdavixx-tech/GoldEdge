"""Experimental optimization of the frozen time-only matched replay.

Synthetic benchmark only until equivalence qualification. Does not replace
HYP-002 runner, change its code, access archives or write its ledger.
"""
from datetime import timedelta
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
from functools import lru_cache
import math

from .execution import Quote, Replay, check
from .hyp002_core import ARMS, MatchedOrders, make_order
from .hyp002_runner import ScenarioRun, local_date
from .qa_sessions import local_to_utc

CACHE_SIZE=32768


@lru_cache(maxsize=CACHE_SIZE)
def rounded_price(raw,side,slippage,tick_size):
    # Exactly the reference Decimal algorithm, not approximate binary rounding.
    tick=Decimal(str(tick_size))
    price=Decimal(str(raw))+side*Decimal(str(slippage))
    return float((price/tick).to_integral_value(
        rounding=ROUND_CEILING if side==1 else ROUND_FLOOR)*tick)


@lru_cache(maxsize=CACHE_SIZE)
def widened_prices(bid,ask,multiplier):
    b,a=Decimal(str(bid)),Decimal(str(ask))
    mid=(b+a)/2
    half=(a-b)*multiplier/2
    return float(mid-half),float(mid+half)


def clear_caches():
    rounded_price.cache_clear()
    widened_prices.cache_clear()


class CachedReplay(Replay):
    def side_price(self,q,side):
        o=self.order
        raw=q.ask if side==1 else q.bid
        if o.tick_size is None:
            return super().side_price(q,side)
        return rounded_price(raw,side,o.slippage_price,o.tick_size)


class FastMatchedOrders(MatchedOrders):
    """Identical orders with identical direction share one execution state.

    Restricted to fixed-size, no-stop, time-only HYP-002 specifications.
    The four accounts remain independent; snapshots and marks are per arm.
    """
    def __init__(self,row,scenario):
        check(row["reason"]=="signal" and set(row["directions"])==set(ARMS),"Invalid signal")
        self.decision_ms=row["decision_ms"]
        self.scenario=scenario
        self.unique={}
        self.replays={}
        for a in ARMS:
            d=row["directions"][a]
            if d not in self.unique:
                order=make_order(self.decision_ms,d,scenario)
                check(order.stop_distance is None,"Shared engine requires no stops")
                self.unique[d]=CachedReplay(order)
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
            b,a=widened_prices(q.bid,q.ask,self.scenario.spread_multiplier)
            adjusted=Quote(q.ts,b,a)
        for r in self.unique.values():
            r.step(adjusted)


class LocalDayCache:
    """Resolve NY date once per actual local-day interval, including DST."""
    def __init__(self):
        self.start=None
        self.end=None
        self.value=None

    def get(self,t):
        if self.start is None or not self.start<=t<self.end:
            d=local_date(t)
            self.start=int(local_to_utc(d,0).timestamp())*1000
            self.end=int(local_to_utc(d+timedelta(days=1),0).timestamp())*1000
            check(self.start<=t<self.end,"Local day interval mismatch")
            self.value=d
        return self.value


class FastScenarioRun(ScenarioRun):
    """Reference accounting and audit format with less per-quote work."""
    def __init__(self,scenario,mark_writer=None):
        super().__init__(scenario,mark_writer)
        self.day_cache=LocalDayCache()
        self.entry_day=None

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
        self.active=FastMatchedOrders(row,self.scenario)
        self.active_row=row
        self.entry_day=None

    def quote(self,q):
        if self.active is None:
            return
        m=self.active
        m.step(q)
        d=self.day_cache.get(q.ts)
        first=next(iter(m.unique.values()))
        if first.entry is not None:
            if self.entry_day is None:
                self.entry_day=local_date(first.entry[0])
            if self.entry_day!=d and not any(x["kind"]=="overnight_exposure" for x in self.issues):
                self.issue("overnight_exposure",q.ts)
            for a,r in m.replays.items():
                if r.last_mark is not None:
                    self.paths[a].mark(d,self.paths[a].balance+r.last_mark)
        if self.mark_writer is not None and all(r.entry is not None for r in m.replays.values()):
            self.mark_writer.writerow([q.ts,m.decision_ms,*(self.paths[a].equity for a in ARMS)])
        # No need to allocate/copy four snapshot dicts for every pending/open tick.
        # All terminal events still go through the reference finish() audit.
        if any(r.exit is not None or r.expired for r in m.unique.values()):
            self.finish(q.ts)
