"""Research-feed mapping and account-currency valuation of linear contracts."""
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
import json
from pathlib import Path

from .risk import next_fill
from .protocol import aware

MARKETS = json.loads(Path(__file__).with_name("instruments.json").read_text())


@dataclass(frozen=True)
class Contract:
    instrument: str
    value_per_price_unit_per_lot: Decimal  # In profit currency per 1.0 quote-price move
    lot_step: Decimal
    min_lots: Decimal
    profit_currency: str
    tick_size: Decimal
    spec_id: str  # Dated account specification or explicitly synthetic scenario

    def __post_init__(self):
        if self.instrument not in MARKETS or not self.spec_id.strip() or not self.profit_currency:
            raise ValueError("unknown instrument or missing specification")
        for value in (self.value_per_price_unit_per_lot, self.lot_step, self.min_lots, self.tick_size):
            if not value.is_finite() or value <= 0:
                raise ValueError("invalid contract specification")

    def lots_for_risk(self, cash_risk, price_distance, fx_to_account):
        """Round down to a tradable size. Gap risk, fees and margin are separate inputs/checks."""
        if any(not v.is_finite() or v<=0 for v in (cash_risk,price_distance,fx_to_account)):
            raise ValueError("risk budget, stop distance and conversion must be positive")
        per_step = price_distance * self.value_per_price_unit_per_lot * fx_to_account * self.lot_step
        lots = (cash_risk // per_step) * self.lot_step
        return lots if lots >= self.min_lots else Decimal(0)


@dataclass(frozen=True)
class Position:
    strategy: str
    contract: Contract
    signed_lots: Decimal
    entry: Decimal

    def __post_init__(self):
        size = abs(self.signed_lots)
        if (not self.strategy or not self.entry.is_finite() or self.entry <= 0 or
                not size.is_finite() or size < self.contract.min_lots or size % self.contract.lot_step):
            raise ValueError("invalid strategy, price or lot size")

    def market_value_change(self, quote, fx_to_account):
        if quote.instrument != self.contract.instrument:
            raise ValueError("wrong instrument for position")
        if not fx_to_account.is_finite() or fx_to_account <= 0:
            raise ValueError("invalid conversion from profit currency to account currency")
        exit_price = quote.bid if self.signed_lots > 0 else quote.ask
        return (exit_price - self.entry) * self.signed_lots * self.contract.value_per_price_unit_per_lot * fx_to_account

    def close_pnl(self, fill, fx_to_account, commission, signed_adjustments):
        """Full close. Fees and signed accruals supplied in account currency for this trade."""
        required_side = "sell" if self.signed_lots > 0 else "buy"
        if (fill["instrument"] != self.contract.instrument or fill["strategy"] != self.strategy
                or fill["side"] != required_side or fill["lots"] != abs(self.signed_lots)):
            raise ValueError("exit fill does not match position")
        if (not fill["price"].is_finite() or fill["price"] <= 0 or not fx_to_account.is_finite()
                or fx_to_account <= 0 or not commission.is_finite() or commission < 0
                or not signed_adjustments.is_finite()):
            raise ValueError("invalid exit price, conversion or cash flow")
        gross = (fill["price"]-self.entry)*self.signed_lots*self.contract.value_per_price_unit_per_lot
        return gross*fx_to_account - commission + signed_adjustments


@dataclass(frozen=True)
class Order:
    instrument: str
    strategy: str
    side: str
    time: datetime
    lots: Decimal = Decimal(1)

    def __post_init__(self):
        aware(self.time)
        if not self.lots.is_finite() or self.lots <= 0:
            raise ValueError("order lots must be positive")
        if self.instrument not in MARKETS or not self.strategy or self.side not in ("buy", "sell"):
            raise ValueError("invalid order identity or side")


def execution(order, quotes, latency, slippage, max_wait, *, contract):
    """Route one order through time-ordered research quotes and preserve attribution."""
    if (contract.instrument != order.instrument or order.lots < contract.min_lots
            or order.lots % contract.lot_step):
        raise ValueError("order violates symbol/size specification")
    stream = (q for q in quotes if q.instrument == order.instrument)
    fill = next_fill(stream, order.time, latency, order.side, slippage, max_wait)
    if fill is None:
        return None
    stamp, price = fill
    rounding = ROUND_CEILING if order.side == "buy" else ROUND_FLOOR
    price = (price/contract.tick_size).to_integral_value(rounding=rounding)*contract.tick_size
    if price <= 0:
        raise ValueError("nonpositive tick-rounded fill")
    return {"instrument": order.instrument, "strategy": order.strategy, "side": order.side,
            "time": stamp, "price": price, "lots": order.lots}


def account_equity(cash, positions, marks, fx_marks, account_currency, asof, max_age):
    """Posted cash includes realized P&L, commissions, financing and dividends once.
    Each FX mark is (time, profit-to-account rate); same-currency conversion is one.
    """
    aware(asof)
    if max_age < timedelta(0) or not cash.is_finite():
        raise ValueError("invalid max age or cash")
    equity = cash
    for pos in positions:
        q = marks[pos.contract.instrument]
        currency = pos.contract.profit_currency
        fx_time, rate = (asof, Decimal(1)) if currency == account_currency else fx_marks[currency]
        if any(not timedelta(0) <= asof-aware(stamp) <= max_age for stamp in (q.time, fx_time)):
            raise ValueError("future or stale portfolio mark")
        equity += pos.market_value_change(q, rate)
    return equity
