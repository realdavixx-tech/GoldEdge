"""Retail strategy primitives for PR #95.

Pure quote-state signals and reference/cached bracket execution. No historical
loader, registration, account-level risk engine, broker connection or run CLI.
Calendar, news, margin, cash-event, partition and coverage gates belong to the
caller. These are engineering components, not a frozen experiment.
"""
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
from statistics import median
from math import isfinite

from .execution import Replay, check
from .shared_execution import CachedPricing


def dec(value):
    return Decimal(str(value))


def positive(value):
    return isfinite(value) and value > 0


def midpoint(q):
    return (dec(q.bid) + dec(q.ask)) / 2


def width(q):
    return dec(q.ask) - dec(q.bid)


def rounded_distance(distance, tick):
    check(positive(distance) and positive(tick), "Invalid distance or grid")
    t = dec(tick)
    return float((dec(distance) / t).to_integral_value(rounding=ROUND_CEILING) * t)


def stressed_friction(spread, contract, tick=.01, slip=.10, fee=7.):
    """Planning price-unit friction, not a charge on top of replay P&L."""
    check(positive(spread) and positive(contract) and positive(tick)
          and isfinite(slip) and slip >= 0 and isfinite(fee) and fee >= 0,
          "Invalid stress inputs")
    return 2*dec(spread) + 2*dec(slip) + 2*dec(fee)/dec(contract) + 2*dec(tick)


def risk_lots(budget, distance, contract, lot_step, min_lot, max_lot,
              tick, stress_slip, stress_fee, gap_fraction=.25,
              financing_per_lot=0.):
    """Floor fixed risk to lot grid; separate caller margin/size-tier gate.

    Distance runs from the executed entry to the liquidation-side trigger.
    Reserve adverse exit slip, gap, two fees, rounding and supplied financing.
    Returns zero if even the minimum lot does not fit.
    """
    check(all(positive(v) for v in (budget, distance, contract, lot_step,
                                   min_lot, max_lot, tick)),
          "Invalid sizing inputs")
    check(all(isfinite(v) and v >= 0 for v in (stress_slip, stress_fee,
                                               gap_fraction, financing_per_lot))
          and min_lot <= max_lot, "Invalid reserves or bounds")
    d = dec(rounded_distance(distance, tick))
    loss = dec(contract)*(d*(1+dec(gap_fraction))+dec(stress_slip)+2*dec(tick))
    loss += 2*dec(stress_fee)+dec(financing_per_lot)
    step = dec(lot_step)
    lots = (min(dec(max_lot),dec(budget)/loss)/step).to_integral_value(
        rounding=ROUND_FLOOR)*step
    return float(lots) if lots >= dec(min_lot) else 0.


class WithdrawalFormation:
    """Bounded state for the 09:30–10:00 gold formation in PR #95.

    Explicit UTC millisecond clocks are supplied by the approved calendar.
    Pass original native quotes, never stress-adjusted quotes. No later quote
    may enter formation. The largest expansion binds even if it fails later.
    """
    def __init__(self, start_ms, decision_ms):
        check(type(start_ms) is int and type(decision_ms) is int
              and decision_ms-start_ms == 1800000, "Invalid formation clocks")
        self.start = start_ms
        self.decision = decision_ms
        self.first = self.last = self.before = None
        self.direction = 0
        self.expansion = Decimal(0)
        self.gap = False
        self.sealed = False

    def observe(self, q):
        check(not self.sealed and self.start <= q.ts < self.decision,
              "Quote outside open formation")
        p = self.last
        check(p is None or q.ts > p.ts, "Nonchronological formation quote")
        if self.first is None:
            self.first = q
        if p is not None:
            elapsed = q.ts-p.ts
            self.gap |= elapsed > 60000
            old, new = width(p), width(q)
            if elapsed <= 10000 and old > 0 and new >= 2*old:
                d = 0
                if q.ask == p.ask and q.bid < p.bid:
                    d = 1
                elif q.bid == p.bid and q.ask > p.ask:
                    d = -1
                if d and new-old > self.expansion:
                    self.before, self.direction, self.expansion = p,d,new-old
        self.last = q

    def seal(self):
        self.sealed = True
        result = {"decision_ms":self.decision,"direction":0,"reason":"no_event"}
        if self.first is None:
            result["reason"] = "empty_formation"
        elif self.first.ts-self.start > 10000 or self.decision-self.last.ts > 10000:
            result["reason"] = "stale_formation"
        elif self.gap:
            result["reason"] = "formation_gap"
        elif self.before is not None:
            p,q,d = self.before,self.last,self.direction
            result["event_reference_ms"] = p.ts
            if not 0 < width(q) <= width(p):
                result["reason"] = "width_not_restored"
            elif not (q.ask < p.bid if d == 1 else q.bid > p.ask):
                result["reason"] = "market_not_displaced"
            else:
                side = dec(q.ask if d == 1 else q.bid)
                distance = d*(midpoint(p)-side)/2
                friction = stressed_friction(width(q),100)
                result.update(distance=float(distance),stress_friction=float(friction))
                if distance <= 0 or friction > distance/4:
                    result["reason"] = "cost_screen"
                else:
                    result.update(direction=d,reason="signal")
        return result


def closing_demand(decision_ms, current, previous_close_ms, previous,
                   prior_ranges):
    """US100 15:30 direction and 20-session median stop.

    Caller must supply the actual previous scheduled close and 20 verified,
    completed 15:30–16:00 ranges, not cherry-picked available sessions.
    This function does not qualify those inputs or any calendar.
    """
    result = {"decision_ms":decision_ms,"direction":0,"reason":"missing_input"}
    if current is None or previous is None or len(prior_ranges) != 20:
        return result
    check(previous_close_ms < decision_ms, "Invalid close clock")
    if not (0 < decision_ms-current.ts <= 10000
            and 0 < previous_close_ms-previous.ts <= 10000):
        result["reason"] = "stale_anchor"
        return result
    if not (0 < width(current) <= 2 and width(previous) > 0
            and all(positive(v) for v in prior_ranges)):
        result["reason"] = "invalid_width_or_range"
        return result
    move = midpoint(current)-midpoint(previous)
    if not move:
        result["reason"] = "tie"
        return result
    d = 1 if move > 0 else -1
    distance = median(prior_ranges)
    friction = stressed_friction(width(current),1,slip=.50,fee=1.)
    result.update(distance=float(distance),stress_friction=float(friction))
    if friction > dec(distance)/4:
        result["reason"] = "cost_screen"
    else:
        result.update(direction=d,reason="signal")
    return result


class BracketReplay(Replay):
    """Absolute time exit plus stop and optional target, one order.

    Accepts the scenario-adjusted quote stream (signals use original quotes).
    Both bracket triggers use liquidation sides, followed by adverse delayed
    execution. Stop gaps remain losses; target fills are capped at the target.
    Mark-to-market remains uncapped conservative liquidation. Entry deadline
    follows PR #95 (decision + entry_window_ms, inclusive). No broker orders.
    The default requires strictly increasing timestamps. Feed-order ties can
    be enabled for native index quotes and do not advance execution latency.
    """
    def __init__(self, order, exit_ms, target_distance=None, *, allow_ties=False):
        super().__init__(order)
        check(type(exit_ms) is int and exit_ms > order.decision_ms
              and order.stop_distance is not None and order.tick_size is not None,
              "Absolute clock, stop and grid required")
        self.exit_ms = exit_ms
        self.allow_ties = allow_ties
        self.deadline = min(order.decision_ms+order.entry_window_ms,exit_ms-1)
        self.stop_distance = rounded_distance(order.stop_distance,order.tick_size)
        self.target_distance = (None if target_distance is None else
                                rounded_distance(target_distance,order.tick_size))
        self.stop = self.target = None

    def request_exit(self, t, reason):
        self.exit_request,self.reason = t,reason
        self.event("exit_request",t,reason=reason)

    def step(self, q):
        check(self.last_ts is None or q.ts > self.last_ts
              or (self.allow_ties and q.ts == self.last_ts),
              "Nonchronological bracket quote")
        self.last_ts = q.ts
        if self.expired or self.exit is not None:
            return
        o = self.order
        if self.entry is None:
            if q.ts > self.deadline:
                self.expired = True
                self.event("entry_expired",self.deadline+1)
                return
            if q.ts <= o.decision_ms or q.ts < self.entry_ready:
                return
            price = self.side_price(q,o.direction)
            check(positive(price),"Invalid entry price")
            self.entry = (q.ts,price)
            self.stop = dec(price)-o.direction*dec(self.stop_distance)
            if self.target_distance is not None:
                self.target = dec(price)+o.direction*dec(self.target_distance)
            check(self.stop > 0 and (self.target is None or self.target > 0),
                  "Invalid bracket level")
            self.event("entry_fill",q.ts,price=price,bid=q.bid,ask=q.ask)
        px = self.exit_price(q)
        self.last_mark = self.net(px)
        self.trough = min(self.trough,self.last_mark)
        liquidation = dec(q.bid if o.direction == 1 else q.ask)
        if self.exit_request is None:
            if q.ts >= self.exit_ms:
                self.request_exit(self.exit_ms,"scheduled")
            elif o.direction*(liquidation-self.stop) <= 0:
                self.request_exit(q.ts,"stop_observed")
            elif self.target is not None and o.direction*(liquidation-self.target) >= 0:
                self.request_exit(q.ts,"target_observed")
        if (self.exit_request is not None and q.ts > self.exit_request
                and q.ts >= self.exit_request+o.exit_latency_ms):
            if self.reason == "target_observed":
                # Never credit a favorable overshoot, but keep adverse gaps.
                target = float(self.target)
                px = min(px,target) if o.direction == 1 else max(px,target)
            self.exit = (q.ts,px)
            self.last_mark = self.net(px)
            self.trough = min(self.trough,self.last_mark)
            self.event("exit_fill",q.ts,price=px,bid=q.bid,ask=q.ask,reason=self.reason)

    def snapshot(self,t):
        s = super().snapshot(t)
        if self.entry is None and not self.expired:
            s["status"] = "entry_pending" if t <= self.deadline else "entry_expired"
        if self.entry is not None and self.exit_request is None:
            s["exit_request_ms"] = self.exit_ms if t >= self.exit_ms else None
            s["exit_reason"] = "scheduled" if t >= self.exit_ms else None
        return s


class CachedBracketReplay(CachedPricing,BracketReplay):
    """Same order-state rules; exact cached Decimal price preparation only."""
