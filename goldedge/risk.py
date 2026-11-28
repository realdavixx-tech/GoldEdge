"""Fixed-size USD account arithmetic. Values are Decimal for fills, cents for risk paths."""
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from random import Random

from .protocol import aware


@dataclass(frozen=True)
class Quote:
    time: datetime
    bid: Decimal
    ask: Decimal
    instrument: str | None = None

    def __post_init__(self):
        aware(self.time)
        if not (self.bid.is_finite() and self.ask.is_finite() and 0 < self.bid <= self.ask):
            raise ValueError("invalid bid/ask")


def next_fill(quotes, decision, latency, side, slippage, max_wait):
    """Input quotes in verified source order. Staleness bound includes latency."""
    aware(decision)
    if side not in ('buy', 'sell') or not slippage.is_finite() or slippage < 0:
        raise ValueError("invalid side or adverse slippage in quote-price units")
    if latency < timedelta(0) or max_wait < latency:
        raise ValueError("invalid latency or maximum wait")
    for quote in quotes:
        if quote.time > decision + max_wait:
            break
        if quote.time > decision and quote.time >= decision + latency:
            price = quote.ask + slippage if side == 'buy' else quote.bid - slippage
            if price <= 0:
                raise ValueError("invalid execution price")
            return quote.time, price
    return None


def pnl_usd(direction, entry, exit_price, ounces, fees, signed_carry):
    """Legacy unit-exposure helper. Multi-instrument callers use Contract and Position."""
    if direction not in ('long', 'short'):
        raise ValueError("invalid position direction")
    if not all(x.is_finite() for x in (entry, exit_price, ounces, fees, signed_carry)):
        raise ValueError("nonfinite input")
    if min(entry, exit_price, ounces) <= 0 or fees < 0:
        raise ValueError("invalid price, quantity or fees")
    change = exit_price - entry if direction == 'long' else entry - exit_price
    return change * ounces - fees + signed_carry


def loss_breaches(initial, midnight_balance, equity):
    """Check FTMO 2-Step floors. All amounts in USD cents. Equality alone does not breach."""
    if initial <= 0:
        raise ValueError("initial capital must be positive")
    flags = []
    if 100 * equity < 100 * midnight_balance - 5 * initial:
        flags.append("daily")
    if 100 * equity < 90 * initial:
        flags.append("total")
    return flags


@dataclass(frozen=True)
class Day:
    """Flat at both Prague midnights. Net changes in USD cents from opening balance."""
    close: int
    trough: int

    def __post_init__(self):
        if type(self.close) is not int or type(self.trough) is not int:
            raise ValueError("day summaries require integer cents")
        if self.trough > min(0, self.close):
            raise ValueError("trough must include opening and closing equity")


def breach_simulation(days, initial, horizon, block, paths, seed):
    """Moving-block bootstrap of whole consecutive trading days at FIXED exposure."""
    if not (initial > 0 and horizon > 0 and paths > 0 and 1 <= block <= len(days)):
        raise ValueError("invalid bootstrap settings")
    rng = Random(seed)
    counts = {"daily": 0, "total": 0, "any": 0}
    for _ in range(paths):
        balance = initial
        elapsed = 0
        while elapsed < horizon:
            start = rng.randrange(len(days) - block + 1)
            length = min(block, horizon - elapsed)
            flags = []
            for day in days[start:start + length]:
                flags = loss_breaches(initial, balance, balance + day.trough)
                if flags:
                    break
                balance += day.close
            if flags:
                for flag in flags:
                    counts[flag] += 1
                counts["any"] += 1
                break
            elapsed += length
    return {"paths": paths, "horizon_days": horizon, "block_days": block,
            "seed": seed, "paths_with_floor_violation_on_first_breach_day": counts}
