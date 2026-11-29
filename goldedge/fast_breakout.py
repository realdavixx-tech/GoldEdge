"""Synthetic-only HYP-004 optimization adapter; reference unchanged."""
from .execution import Order,check
from .hyp004_core import ARMS,LOTS,CONTRACT,NoonReplay,MatchedBreakout
from .hyp004_runner import BreakoutRun
from .shared_execution import CachedPricing,SharedOrders,SharedAccountLoop


class CachedNoonReplay(CachedPricing,NoonReplay):
    pass


class FastMatchedBreakout(SharedOrders,MatchedBreakout):
    def __init__(self,row,scenario):
        check(row["reason"]=="signal" and tuple(row["directions"])==ARMS,
              "Invalid ordered breakout arms")
        self.decision_ms=row["decision_ms"]
        self.scenario=scenario
        self.last_ts=None
        self.long_gap=False
        def factory(a):
            o=Order(self.decision_ms,row["directions"][a],LOTS,CONTRACT,1,
                    scenario.latency_ms,scenario.latency_ms,30000,
                    scenario.slippage,scenario.fee,tick_size=.01)
            return o,(row["cutoff_ms"],row["noon_ms"]),CachedNoonReplay
        self.configure_shared(ARMS,factory)


class FastBreakoutRun(SharedAccountLoop,BreakoutRun):
    def submit(self,row):
        t=row["decision_ms"]
        self.advance(t)
        check(row["reason"]=="signal","Unexpected execution event")
        self.counts["signal"]+=1
        if self.active is not None:
            self.issue("overlapping_signal",t)
            self.counts["overlap"]+=1
            return
        self.active=FastMatchedBreakout(row,self.scenario)
        self.active_row=row
