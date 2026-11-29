"""Synthetic fixed-clock signal scheduler. No archive loader or trading strategy."""
from dataclasses import dataclass, replace
from collections import Counter
from .execution import Order, check


@dataclass(frozen=True)
class Observation:
    decision_ms: int
    quote_ts: int
    bid: float
    ask: float

    @property
    def midpoint(self):
        return (self.bid+self.ask)/2


@dataclass(frozen=True)
class ClockSpec:
    start_ms: int
    end_ms: int
    interval_ms: int
    max_age_ms: int
    history_size: int
    def __post_init__(self):
        for name in ("start_ms","end_ms","interval_ms","max_age_ms","history_size"):
            v=getattr(self,name)
            check(type(v) is int and v>=0,"Invalid "+name)
        check(self.end_ms>self.start_ms,"Empty clock")
        check(self.interval_ms>0 and self.max_age_ms>0 and self.history_size>0,"Positive clock parameters required")


class SignalClock:
    """One-shot chronological driver for an initially unused AccountReplay.

    Strategy receives an immutable tuple of consecutive fresh clock samples,
    including the current sample, and returns -1, 0 or +1. The callback must
    be deterministic, pure and use only supplied observations; Python cannot
    sandbox a malicious or externally stateful callback.
    Quotes at the boundary are processed by the account but excluded from the
    signal's observation. Decisions and orders use a fixed template.
    """
    def __init__(self,account,spec,template,strategy,*,recorder=None):
        check(account.clock is None,"Account must be unused")
        check(isinstance(template,Order),"Order template required")
        check(callable(strategy),"Strategy callback required")
        self.account=account
        self.spec=spec
        self.template=template
        self.strategy=strategy
        self.recorder=recorder
        self.decision_counts=Counter()
        self.decisions=[]
        self.used=False

    def run(self,quotes,*,as_of_ms=None):
        check(not self.used,"Scheduler is one-shot")
        self.used=True
        s=self.spec
        cutoff=s.end_ms if as_of_ms is None else as_of_ms
        check(type(cutoff) is int and s.start_ms<=cutoff<=s.end_ms,"Invalid replay cutoff")
        stream=iter(quotes)
        previous=None
        def pull():
            nonlocal previous
            q=next(stream,None)
            if q is not None:
                check(previous is None or q.ts>previous,"Nonchronological quote stream")
                previous=q.ts
            return q
        pending=pull()
        prior=None
        history=[]
        for t in range(s.start_ms,s.end_ms,s.interval_ms):
            if t>cutoff:
                break
            while pending is not None and pending.ts<t:
                self.account.quote(pending)
                prior=pending
                pending=pull()
            # Freeze the signal input strictly before the boundary.
            sample=prior
            if pending is not None and pending.ts==t:
                self.account.quote(pending)
                prior=pending
                pending=pull()
            self.account.advance(t)
            age=None if sample is None else t-sample.ts
            row={"decision_ms":t,"quote_ts":None if sample is None else sample.ts,
                 "age_ms":age,"direction":None,"accepted":None}
            if age is None or age>s.max_age_ms:
                history.clear()
                row["status"]="no_prior" if age is None else "stale"
            else:
                check(age>0,"Noncausal observation")
                history.append(Observation(t,sample.ts,sample.bid,sample.ask))
                history=history[-s.history_size:]
                if len(history)<s.history_size:
                    row["status"]="warmup"
                else:
                    direction=self.strategy(tuple(history))
                    check(type(direction) is int and direction in (-1,0,1),"Invalid signal")
                    row["direction"]=direction
                    if direction==0:
                        row["status"]="flat_signal"
                    else:
                        accepted=self.account.submit(replace(self.template,decision_ms=t,direction=direction))
                        row["accepted"]=accepted
                        row["status"]="submitted" if accepted else "rejected"
            self.decision_counts[row['status']]+=1
            if self.recorder is None:
                self.decisions.append(row)
            else:
                self.recorder.write('decisions',row)
        # No decisions at the exclusive end. Process terminal quotes through
        # cutoff, then certify the clock; unresolved exposure stays open.
        while pending is not None and pending.ts<=cutoff:
            self.account.quote(pending)
            pending=pull()
        self.account.advance(cutoff)
        return {"decisions":[dict(r) for r in self.decisions],
                "decision_counts":dict(self.decision_counts),
                "account":self.account.snapshot()}
