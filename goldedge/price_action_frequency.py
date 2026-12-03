"""BOOK-010 frequency-only screen, new swing-based proxy.

No exits, fills, returns, P&L or trading. Each raw crossing is causal:
the candidate is defined using completed bars, then the subsequent
quote group is examined in order. All numerical rules are fixed SIs.
"""
from argparse import ArgumentParser
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from statistics import median

import numpy as np

from . import ledger
from .execution import check
from .price_action_discovery import write_new, encode
from .price_action_discovery_data import (
    INVENTORY_SHA256, QA_SHA256, EXPECTED_TICKS, load_day,
    verify_inventory, weekdays,
)
from .price_action_session import SessionClock

PLAN_ID = "BOOK-010-FREQ-002"
FAMILIES = ("DD", "FB", "SB")
RULES = {
    "event_count": 70, "gap_ms": 60000,
    "context_ms": 5400000, "warmup_bars": 100,
    "pivot_radius": 2, "max_swing_bars": 60,
    "min_swing_pips": 12, "min_pullback_pips": 2,
    "depth_band": [0.30, 0.70], "author_core": [0.40, 0.60],
    "ema_period": 20, "ema_slope_bars": 5, "ema_tolerance_pips": 2,
    "doji_range_pips": 3, "doji_body_fraction": 0.25,
    "dd_level_dispersion_pips": 2,
    "fb_min_efficiency": 0.60, "fb_range_or_speed_ratio": 1.5,
    "fb_signal_max_pips": 7,
    "sb_retest_tolerance_pips": 2, "sb_expiry_bars": 12,
    "entry_break_pips": 1, "spread_max_pipettes": 10,
    "portfolio_separation_ms": 300000,
}


@dataclass(frozen=True)
class Bar:
    start_ms: int
    end_ms: int
    open: int
    high: int
    low: int
    close: int


@dataclass
class Swing:
    anchor_index: int
    peak_index: int
    anchor: int
    peak: int
    first: tuple | None = None  # bar index, adverse extreme, trigger
    retest_index: int | None = None
    emitted_dd: bool = False
    emitted_sb: bool = False
    adverse: int | None = None


def first_cross(prices, direction, trigger, peak, invalid):
    """First crossing after setup, before continuation/anchor invalidation.

    All prices oriented by direction. Crossing wins on its own event
    unless it is already beyond the allowed swing bounds.
    """
    for j, p in enumerate(prices):
        q = int(p)*direction
        if q > peak or q <= invalid:
            return None
        if q >= trigger:
            return j
    return None


def signal_prices(bid, ask):
    # Source loader verifies the 5-decimal grid. Round midpoint
    # to whole pips half-up using integer pipettes, not float ties.
    b = np.rint(np.asarray(bid)*100000).astype(np.int64)
    a = np.rint(np.asarray(ask)*100000).astype(np.int64)
    return (b+a+10)//20, a-b


def oriented(bar, direction):
    return (direction*bar.open,
            bar.high if direction == 1 else -bar.low,
            bar.low if direction == 1 else -bar.high,
            direction*bar.close)


def is_small(bar):
    width = bar.high-bar.low
    return width <= 3 or abs(bar.close-bar.open) <= 0.25*width


class Scanner:
    def __init__(self, clock):
        self.clock = clock
        self.bars = []
        self.ema = []
        self.anchor = {1: None, -1: None}
        self.swing = {1: None, -1: None}
        self.counts = Counter()
        self.events = []
        self.ready = False

    def close(self, bar):
        self.bars.append(bar)
        i = len(self.bars)-1
        if i < 19:
            self.ema.append(None)
        elif i == 19:
            self.ema.append(sum(b.close for b in self.bars)/20)
        else:
            self.ema.append(self.ema[-1]+(2/21)*(bar.close-self.ema[-1]))
        if i >= 4:
            p = i-2
            for d in (1, -1):
                low = oriented(self.bars[p], d)[2]
                if all(low < oriented(self.bars[j], d)[2]
                       for j in range(p-2, p+3) if j != p):
                    self.anchor[d] = p

    def candidate(self, d):
        """Use only the completed bar prefix; no future swing labels."""
        bars = self.bars
        i = len(bars)-1
        a = self.anchor[d]
        # A pivot confirmed during a pullback must not overwrite the
        # active impulse. Keep its identity until a new extreme,
        # anchor violation or age expiry; otherwise SB loses its
        # first-break history precisely when the retest confirms.
        previous = self.swing[d]
        if previous is not None:
            current_high = oriented(bars[i], d)[1]
            current_low = oriented(bars[i], d)[2]
            if (i-previous.anchor_index <= RULES["max_swing_bars"]
                    and current_high <= previous.peak
                    and current_low > previous.anchor):
                a = previous.anchor_index
            else:
                self.swing[d] = None
        if a is None or i-a > RULES["max_swing_bars"] or i-a < 3:
            return None
        origin = oriented(bars[a], d)[2]
        highs = [oriented(b, d)[1] for b in bars[a:i+1]]
        # Earliest occurrence of extreme; require a later completed pullback.
        extreme = max(highs)
        p = a+highs.index(extreme)
        impulse = extreme-origin
        if impulse < 12 or p >= i or p == a:
            return None
        lows = [oriented(b, d)[2] for b in bars[p+1:i+1]]
        low = min(lows)
        if low <= origin or extreme-low < 2:
            return None
        state = self.swing[d]
        if state is None or (state.anchor_index, state.peak_index) != (a, p):
            state = Swing(a, p, origin, extreme, adverse=low)
            self.swing[d] = state
        state.adverse = min(state.adverse, low)
        depth = (extreme-state.adverse)/impulse
        current = (extreme-oriented(bars[i], d)[3])/impulse
        # A first break is consumed even if the depth or other
        # qualitative conditions fail. A subsequent break is not FB.
        trigger = oriented(bars[i], d)[1]+1
        band = 0.30 <= depth <= 0.70 and current > 0
        near = bars[i].low-2 <= self.ema[i] <= bars[i].high+2
        trend = d*(self.ema[i]-self.ema[i-5]) > 0
        dd = False
        if i-p >= 2 and not state.emitted_dd:
            group = bars[i-1:i+1]
            side = [oriented(b, d)[1] for b in group]
            impulse_ranges = [b.high-b.low for b in bars[a+1:p+1]]
            dd = (band and near and trend and all(is_small(b) for b in group)
                  and max(side)-min(side) <= 2
                  and median(b.high-b.low for b in group) <= median(impulse_ranges))
        fb = False
        if state.first is None:
            move = bars[a+1:p+1]
            reference = bars[max(0,a-10):a]
            if reference and move:
                changes = [oriented(b, d)[3] for b in bars[a:p+1]]
                path = sum(abs(y-x) for x,y in zip(changes, changes[1:]))
                efficiency = max(0, changes[-1]-changes[0])/path if path else 0
                ref_range = median(b.high-b.low for b in reference)
                move_range = median(b.high-b.low for b in move)
                ref_ms = median(max(1,b.end_ms-b.start_ms) for b in reference)
                move_ms = median(max(1,b.end_ms-b.start_ms) for b in move)
                abrupt = ((ref_range > 0 and move_range >= 1.5*ref_range)
                          or ref_ms >= 1.5*move_ms)
                fb = (band and efficiency >= 0.60 and abrupt
                      and bars[i].high-bars[i].low <= 7)
        sb = False
        if state.first is not None and not state.emitted_sb:
            first_bar, first_low, first_trigger = state.first
            if first_bar < i <= first_bar+12:
                # A completed countertrend retest after the first
                # break, not a second hit of the same signal line.
                if (oriented(bars[i], d)[2] <= first_low+2
                        and oriented(bars[i], d)[3] < first_trigger):
                    state.retest_index = i
                sb = (band and near and trend
                      and state.retest_index is not None)
        dd_trigger = max(oriented(b,d)[1] for b in bars[i-1:i+1])+1
        return state, trigger, dd_trigger, dd, fb, sb, depth

    def observe(self, ts, prices, spreads):
        if not len(prices) or len(self.bars) < 100:
            return
        i = len(self.bars)-1
        first_ms = self.bars[0].start_ms
        mask = ((ts >= self.clock.entry_start_ms)
                & (ts < self.clock.entry_end_ms)
                & (ts-first_ms >= 5400000))
        if mask.any():
            self.ready = True
        # Context before the entry window is also observed so first
        # attempts cannot be retrospectively reclassified as new.
        for d in (1, -1):
            candidate = self.candidate(d)
            if candidate is None:
                continue
            state, trigger, dd_trigger, dd, fb, sb, depth = candidate
            if mask.any():
                self.counts["swing_bar_evaluations"] += 1
                self.counts["depth_band_evaluations"] += int(0.30 <= depth <= 0.70)
                for family, armed in (("DD",dd),("FB",fb),("SB",sb)):
                    self.counts[family+"_armed_bar_evaluations"] += int(armed)
            valid_low = max(state.anchor, int(np.ceil(state.peak-0.70*(state.peak-state.anchor)))-1)
            first_hit = first_cross(prices, d, trigger, state.peak, state.anchor)
            hits = []
            if dd:
                j = first_cross(prices, d, dd_trigger, state.peak, valid_low)
                if j is not None:
                    state.emitted_dd = True
                    hits.append(("DD", j))
            if state.first is None and first_hit is not None:
                state.first = (i+1, state.adverse, trigger)
                if fb and first_cross(prices, d, trigger, state.peak, valid_low) == first_hit:
                    hits.append(("FB", first_hit))
            elif sb:
                j = first_cross(prices, d, trigger, state.peak, valid_low)
                if j is not None:
                    state.emitted_sb = True
                    hits.append(("SB", j))
            for family, j in hits:
                self.counts[family+"_crossings_all_clock"] += 1
                if not mask[j]:
                    continue
                self.counts[family+"_in_window"] += 1
                if spreads[j] > 10:
                    self.counts[family+"_spread_rejected"] += 1
                    continue
                self.events.append({
                    "family": family, "ts": int(ts[j]), "direction": d,
                    "depth": depth, "author_core_depth": 0.4 <= depth <= 0.6,
                    "spread_pipettes": int(spreads[j]),
                })


def scan_day(day, quotes):
    clock = SessionClock.london_discovery(day)
    events = []
    counts = Counter()
    ready = False
    if quotes:
        ts = np.fromiter((q.ts for q in quotes), dtype=np.int64)
        price, spread = signal_prices([q.bid for q in quotes], [q.ask for q in quotes])
        boundaries = np.r_[0, np.flatnonzero(np.diff(ts)>60000)+1, len(ts)]
        for a,b in zip(boundaries[:-1], boundaries[1:]):
            scanner = Scanner(clock)
            for x in range(int(a),int(b),70):
                y = min(x+70,int(b))
                scanner.observe(ts[x:y],price[x:y],spread[x:y])
                if y-x == 70:
                    p = price[x:y]
                    scanner.close(Bar(int(ts[x]),int(ts[y-1]),int(p[0]),
                                      int(p.max()),int(p.min()),int(p[-1])))
            events.extend(scanner.events)
            counts.update(scanner.counts)
            ready |= scanner.ready
    events.sort(key=lambda e:(e["ts"],e["family"],e["direction"]))
    # One shared opportunity per five minutes; not a position-occupancy
    # simulation. Report raw labels and conservative clustered count.
    clustered = []
    for event in events:
        if not clustered or event["ts"]-clustered[-1]["ts"] >= 300000:
            clustered.append(event)
    return {"date":day.isoformat(),"raw_events":len(quotes),"ready":ready,
            "signals":events,"counts":dict(counts),
            "portfolio_opportunities":len(clustered)}


def summarize_days(days):
    ready = sum(r["ready"] for r in days)
    n = len(days)
    family = Counter(e["family"] for r in days for e in r["signals"])
    core = Counter(e["family"] for r in days for e in r["signals"]
                   if e["author_core_depth"])
    diagnostics = Counter()
    for r in days:
        diagnostics.update(r["counts"])
    opportunities = sum(r["portfolio_opportunities"] for r in days)
    active = sum(r["portfolio_opportunities"]>0 for r in days)
    return {"calendar_days":n,"context_ready_days":ready,
            "missing_days":sum(r["raw_events"]==0 for r in days),
            "labels":{f:family[f] for f in FAMILIES},
            "labels_per_ready_day":{f:family[f]/ready if ready else None for f in FAMILIES},
            "family_active_days":{f:sum(any(e["family"]==f for e in r["signals"])
                                        for r in days) for f in FAMILIES},
            "diagnostics":dict(diagnostics),
            "core_depth_labels":{f:core[f] for f in FAMILIES},
            "portfolio_opportunities":opportunities,
            "opportunities_per_ready_day":opportunities/ready if ready else None,
            "opportunities_per_calendar_day":opportunities/n if n else None,
            "active_days":active,"active_share_ready":active/ready if ready else None,
            "at_least_one_per_ready_day_on_average":bool(ready and opportunities>=ready),
            "at_least_one_per_calendar_day_on_average":bool(n and opportunities>=n)}


def plan():
    return {"id":PLAN_ID,"kind":"exploratory_signal_frequency",
            "question":"Do causal variable-length swing DD/FB/SB proxies produce enough opportunities for the portfolio target?",
            "inputs":"Exact EURUSD 2015–2021 discovery inventory only",
            "method":"70-event midpoint bars; causal swing anchor and subsequent raw crossing; fixed 3 families; no P&L",
            "decision_rule":"Target >=1 clustered opportunity per eligible day and report calendar-day rate and active-day share; not actual trades or evidence of profit.",
            "rules":RULES,"inventory_sha256":INVENTORY_SHA256,
            "qa_sha256":QA_SHA256,"prior_plan":"BOOK-010-EURUSD-EXP-001",
            "trial_budget":3,"reserved_validation_allowed":False,"live_execution_allowed":False}


def run():
    root = ledger.ROOT.resolve()
    git = lambda *a: subprocess.check_output(["git","-C",str(root),*a],text=True).strip()
    check(git("branch","--show-current")=="main"
          and git("rev-parse","HEAD")==git("rev-parse","origin/main")
          and not git("status","--porcelain"),"Use clean synchronized main")
    db=root/"local"/"registry.sqlite3"
    check(ledger.DB==db and db.is_file() and db.resolve()==db,"Central registry required")
    check(not any(Path(str(db)+s).exists() for s in ("-wal","-shm","-journal")),
          "Registry busy")
    # Verify the completed prior attempt and preserve its evidence.
    old=root/"local/research/BOOK-010/discovery-09559778-0f3f-4544-b0e0-c729f481af71/summary.json"
    check(sha256(old.read_bytes()).hexdigest()=="d4295db75e4357bf222d33e93f6ee46fd31f6201c791a52d276e29aeed261326",
          "Prior summary fingerprint mismatch")
    spec=plan()
    check((root/"local").resolve()==root/"local"
          and old.resolve(strict=True)==old,"Redirected evidence path")
    lock=root/"local"/"book010-discovery.lock"
    with lock.open("x") as f:
        f.write(PLAN_ID)
    attempt=None
    try:
        ledger.register(spec,db=db)
        attempt=ledger.start(PLAN_ID,{"commit":git("rev-parse","HEAD"),
            "plan_sha256":sha256(encode(spec).encode()).hexdigest(),
            "scope":"frequency only"},db=db,once=True)
        out=old.parent.parent/("frequency-"+attempt)
        out.mkdir(exist_ok=False)
        entries={e.day:e for e in verify_inventory(root)}
        rows=[]
        for day in weekdays():
            rows.append(scan_day(day,load_day(root,entries[day]) if day in entries else ()))
            if len(rows)%200==0:
                print(f"Scanned {len(rows)}/1827 days",flush=True)
        check(sum(r["raw_events"] for r in rows)==EXPECTED_TICKS,"Input count mismatch")
        report={"plan":spec,"aggregate":summarize_days(rows),
                "annual":{str(y):summarize_days([r for r in rows if r["date"].startswith(str(y))])
                          for y in range(2015,2022)},
                "daily":rows,"scope":"signal counts only; no fills, outcomes or P&L"}
        digest=write_new(out/"frequency.json",report)
        check(sha256((out/"frequency.json").read_bytes()).hexdigest()==digest,
              "Report hash mismatch")
        ledger.finish(attempt,"completed",{"artifact":str((out/"frequency.json").relative_to(root)),
            "sha256":digest,"aggregate":report["aggregate"]},db=db)
    except BaseException as exc:
        if attempt:
            ledger.finish(attempt,"error",{"error":type(exc).__name__,"retry_allowed":False},db=db)
        raise
    finally:
        lock.unlink()
    print(json.dumps({k:report[k] for k in ("aggregate","annual")},indent=2))
    print("Report:",out/"frequency.json")
    print("SHA256:",digest)


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--run",action="store_true",help="Approve and execute frequency-only screen")
    args=parser.parse_args()
    if args.run:
        run()
    else:
        print(json.dumps(plan(),indent=2))


if __name__=="__main__":
    main()
