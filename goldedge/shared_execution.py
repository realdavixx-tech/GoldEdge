"""Experimental reusable components; no archive or registry access.

Only share execution states for identical order and clock specifications.
Account paths remain independent. Default Decimal context as in fast_replay.
"""
from .execution import Quote,check
from .fast_replay import rounded_price,widened_prices,LocalDayCache


class CachedPricing:
    def side_price(self,q,side):
        o=self.order
        if o.tick_size is None:
            return super().side_price(q,side)
        return rounded_price(q.ask if side==1 else q.bid,side,
                             o.slippage_price,o.tick_size)


class SharedOrders:
    def configure_shared(self,arms,factory):
        self.replays={}
        self.unique={}
        for arm in arms:
            order,clocks,cls=factory(arm)
            key=(order,tuple(clocks),cls)
            if key not in self.unique:
                self.unique[key]=cls(order,*clocks)
            self.replays[arm]=self.unique[key]

    def step(self,q):
        check(q.ts>=self.decision_ms and
              (self.last_ts is None or q.ts>self.last_ts),"Invalid matched quote clock")
        if self.last_ts is not None and q.ts-self.last_ts>60000:
            self.long_gap=True
        self.last_ts=q.ts
        adjusted=q
        if self.scenario.spread_multiplier!=1:
            b,a=widened_prices(q.bid,q.ask,self.scenario.spread_multiplier)
            adjusted=Quote(q.ts,b,a)
        for r in self.unique.values():
            r.step(adjusted)


class SharedAccountLoop:
    """Reuse chronological marking while delegating terminal accounting."""
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.day_cache=LocalDayCache()

    def quote(self,q):
        if self.active is None:
            return
        m=self.active
        m.step(q)
        d=self.day_cache.get(q.ts)
        for a,r in m.replays.items():
            if r.entry is not None and r.last_mark is not None:
                p=self.paths[a]
                p.mark(d,p.balance+r.last_mark)
        if self.mark_writer is not None and all(r.entry is not None for r in m.replays.values()):
            self.mark_writer.writerow([q.ts,m.decision_ms,
                *(self.paths[a].equity for a in m.replays)])
        if any(r.exit is not None or r.expired for r in m.unique.values()):
            self.finish(q.ts)
