"""Reusable exploratory OHLC replay; not FTMO path or executable tick evidence."""
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
from math import sqrt
from statistics import mean, stdev

from .ohlc_signals import evaluate_trial

INITIAL=100000.
MAX_LOTS={"XAUUSD":100,"US100":1000,"EURUSD":50}


def dec(x):
    return Decimal(str(x))


def grid(x,tick,side):
    return (x/tick).to_integral_value(rounding=ROUND_CEILING if side>0 else ROUND_FLOOR)*tick


def size(spec,distance):
    market=spec["instrument_spec"]
    stress=market["stress"]
    tick,V=dec(market["tick_size"]),dec(market["usd_per_price_unit_per_lot"])
    s,j,f=map(dec,(stress["spread"],stress["slippage"],stress["commission_usd_lot_side"]))
    D=dec(distance)
    if D<4*(s+2*j+2*f/V+2*tick):
        return None,"cost_veto"
    D=grid(D,tick,1)
    loss=V*(D*(1+dec(spec["common"]["intraday_gap_reserve_r"]))+j+2*tick)+2*f
    budget=dec(spec["common"]["initial_usd"])*dec(spec["risk_bp"])/10000
    step=dec(market["lot_step"])
    lots=grid(min(dec(MAX_LOTS[spec["instrument"]]),budget/loss),step,-1)
    if lots<dec(market["min_lot"]):
        return None,"lot_veto"
    return (lots,D),None


def simulate(spec,bars,scenario,decisions=None):
    """Independent account per scenario. No scenario-dependent signal or lot sizing.

    Opening and interior bracket rules follow the PR99 contract. Equity curve
    uses opening/closing marks, not an invented path through interior extremes.
    Interior trigger midpoint is a modeled control mark, not an observed quote.
    """
    if spec["timeframe"]=="D1":
        raise ValueError("Intraday runner only")
    decisions=evaluate_trial(spec,bars) if decisions is None else decisions
    if len(decisions)!=len(bars):
        raise ValueError("Decision length mismatch")
    market=spec["instrument_spec"]
    V,tick=dec(market["usd_per_price_unit_per_lot"]),dec(market["tick_size"])
    c=market[scenario]
    half,j,f=dec(c["spread"])/2,dec(c["slippage"]),dec(c["commission_usd_lot_side"])
    balance=dec(INITIAL)
    control_balance=dec(INITIAL)
    trades,curve=[],[]
    daily={}
    counts=Counter()
    pending=None
    position=None
    exit_due=False
    session_filled=False
    current_day=None

    def fill(mid,side):
        return grid(mid+side*(half+j),tick,side)

    def settle(mid,reason,i,side_price=None):
        nonlocal position,balance,control_balance,exit_due
        p=position
        side=p["side"]
        q=p["lots"]*V
        px=fill(mid,-side) if side_price is None else grid(side_price-side*j,tick,-side)
        fees=2*p["lots"]*f
        net=side*(px-p["price"])*q-fees
        gross=side*(mid-p["mid"])*q
        long_net=(fill(mid,-1)-fill(p["mid"],1))*q-fees
        balance+=net
        control_balance+=long_net
        trades.append(dict(entry_day=p["day"],exit_day=bars[i]["day"],
                           entry_bar=p["i"],exit_bar=i,direction=side,lots=float(p["lots"]),
                           entry=float(p["price"]),exit=float(px),gross_usd=float(gross),
                           net_usd=float(net),cost_usd=float(gross-net),
                           control_net_usd=float(long_net),reason=reason,
                           overnight_unverified=p["overnight"],
                           missing_exposure=p["missing"],
                           r=float(net/(p["distance"]*q))))
        counts["exit_"+reason]+=1
        position=None
        exit_due=False

    def bracket(row,i,opening):
        p=position
        side=p["side"]
        stop,target=p["stop"],p["target"]
        if opening:
            mid=dec(row["O"])
            adverse=favorable=mid-side*half
        else:
            adverse=dec(row["L"] if side==1 else row["H"])-side*half
            favorable=dec(row["H"] if side==1 else row["L"])-side*half
        stop_hit=side*(adverse-stop)<=0
        target_hit=target is not None and side*(favorable-target)>=0
        if not opening and stop_hit and target_hit:
            counts["ambiguous_stop_first"]+=1
        if stop_hit:
            px=adverse if opening else stop
            mid=dec(row["O"]) if opening else px+side*half
            settle(mid,"stop_gap" if opening else "stop",i,px)
        elif target_hit:
            mid=dec(row["O"]) if opening else target+side*half
            settle(mid,"target_gap" if opening else "target",i,target)

    def mark(mid):
        if position is None:
            return balance
        p=position
        return balance+p["side"]*(fill(mid,-p["side"])-p["price"])*p["lots"]*V-2*p["lots"]*f

    for i,(row,signal) in enumerate(zip(bars,decisions)):
        day=row["day"]
        if current_day!=day:
            current_day=day
            session_filled=False
            pending=None
            counts["sessions"]+=1
            if position is not None:
                position["overnight"]=True
                exit_due=True
        last=row["session_last"] or i==len(bars)-1
        if position is not None and (last or i>=position["i"]+spec["max_hold_bars"]):
            exit_due=True
        if row["O"] is None:
            counts["missing_bars"]+=1
            if position is not None:
                position["missing"]=True
                counts["missing_exposure_bars"]+=1
            if pending is not None:
                counts["expired_entry"]+=1
            pending=None
            continue
        mid=dec(row["O"])
        occupied=position is not None
        if position is not None:
            curve.append({"day":day,"bar":i,"phase":"open","equity":float(mark(mid))})
            bracket(row,i,True)
            if position is not None and exit_due:
                settle(mid,"timed_or_signal",i)
        if pending is not None and not occupied and position is None and not last and not session_filled:
            side,lots,D,raw_D=pending
            px=fill(mid,side)
            target_r=spec["target_r"]
            target=None if target_r is None else px+side*grid(dec(target_r)*raw_D,tick,1)
            position=dict(side=side,lots=lots,distance=D,price=px,mid=mid,day=day,
                          i=i,stop=px-side*D,target=target,missing=False,overnight=False)
            session_filled=True
            counts["entries"]+=1
            curve.append({"day":day,"bar":i,"phase":"entry","equity":float(mark(mid))})
        pending=None
        if position is not None:
            bracket(row,i,False)
        if position is not None:
            flag=signal["exit_long"] if position["side"]==1 else signal["exit_short"]
            exit_due=exit_due or flag is True
        value=mark(dec(row["C"]))
        curve.append({"day":day,"bar":i,"phase":"close","equity":float(value)})
        daily[day]=float(value)
        # Do not reverse on an exit bar or enter at the final scheduled open.
        if position is None and not session_filled and not occupied and not last:
            side=signal["entry_side"]
            if side in (-1,1):
                counts["signals"]+=1
                nxt=bars[i+1]
                earliest=15*60000
                start=row["open_ms"]-(row["session_bar"]-1)*(row["close_ms"]-row["open_ms"])
                if (nxt["day"]==day and not nxt["session_last"]
                        and nxt["open_ms"]>=start+earliest):
                    sizing,reason=size(spec,signal["stop_distance"])
                    if sizing is None:
                        counts[reason]+=1
                    else:
                        pending=(side,*sizing,dec(signal["stop_distance"]))
                else:
                    counts["clock_veto"]+=1
    counts["unresolved_trades"]=int(position is not None)
    if position is not None:
        counts["unresolved_missing_exposure"]=int(position["missing"])
    return summarize(trades,curve,daily,counts,bars,scenario),trades,curve


def summarize(trades,curve,daily,counts,bars,scenario):
    net=sum(t["net_usd"] for t in trades)
    wins=[t["net_usd"] for t in trades if t["net_usd"]>0]
    losses=[-t["net_usd"] for t in trades if t["net_usd"]<0]
    peak,drawdown=INITIAL,0.
    for row in curve:
        peak=max(peak,row["equity"])
        drawdown=max(drawdown,peak-row["equity"])
    monthly=defaultdict(float)
    annual=defaultdict(float)
    by_day=defaultdict(float)
    trade_counts=Counter()
    for t in trades:
        day=t["exit_day"]
        monthly[day[:7]]+=t["net_usd"]
        annual[day[:4]]+=t["net_usd"]
        by_day[day]+=t["net_usd"]
        trade_counts[day[:4]]+=1
    days=sorted({b["day"] for b in bars})
    # Closed-trade daily return proxy only; no inferred returns for missing open exposure.
    returns=[by_day[d]/INITIAL for d in days]
    sharpe=sqrt(252)*mean(returns)/stdev(returns) if len(returns)>1 and stdev(returns)>0 else None
    return dict(scenario=scenario,counts=dict(counts),trades=len(trades),net_usd=net,
                return_pct=100*net/INITIAL,gross_usd=sum(t["gross_usd"] for t in trades),
                costs_usd=sum(t["cost_usd"] for t in trades),
                control_net_usd=sum(t["control_net_usd"] for t in trades),
                expectancy_usd=net/len(trades) if trades else None,
                expectancy_r=mean(t["r"] for t in trades) if trades else None,
                win_rate=len(wins)/len(trades) if trades else None,
                profit_factor=sum(wins)/sum(losses) if losses else None,
                marked_drawdown_proxy_usd=drawdown,closed_daily_sharpe_proxy=sharpe,
                annual={y:annual[y] for y in map(str,range(2015,2022))},
                annual_trades={y:trade_counts[y] for y in map(str,range(2015,2022))},
                monthly=dict(monthly),long_net_usd=sum(t["net_usd"] for t in trades if t["direction"]==1),
                short_net_usd=sum(t["net_usd"] for t in trades if t["direction"]==-1),
                missing_exposure_trades=sum(t["missing_exposure"] for t in trades),
                unintended_overnight_trades=sum(t["overnight_unverified"] for t in trades))
