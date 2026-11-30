"""V4 isolated scenario arithmetic. No market access, execution or calibrated mode."""
from dataclasses import dataclass
from decimal import Decimal, localcontext, ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP
import hashlib
import json

D = Decimal
ZERO = D("0")


def number(x, *, positive=False, nonnegative=False):
    if not isinstance(x, Decimal) or not x.is_finite():
        raise ValueError("Finite Decimal required")
    # Restrict reference input domain to keep intermediate arithmetic bounded.
    if len(x.as_tuple().digits) > 18 or not -12 <= x.as_tuple().exponent <= 12 or abs(x) > D("1e12"):
        raise ValueError("Outside reference decimal domain")
    if (positive and x <= ZERO) or (nonnegative and x < ZERO):
        raise ValueError("Invalid sign")
    return x


def grid(x, step, rounding):
    return (x / step).to_integral_value(rounding=rounding) * step


@dataclass(frozen=True)
class Contract:
    units: Decimal
    tick: Decimal
    min_lots: Decimal
    step: Decimal
    max_lots: Decimal

    def __post_init__(self):
        for x in (self.units, self.tick, self.min_lots, self.step, self.max_lots):
            number(x, positive=True)
        with localcontext() as ctx:
            ctx.prec = 80
            if self.min_lots > self.max_lots or any(x % self.step for x in (self.min_lots, self.max_lots)):
                raise ValueError("Invalid lot grid")

    def valid_lots(self, lots):
        number(lots, positive=True)
        with localcontext() as ctx:
            ctx.prec = 80
            if not self.min_lots <= lots <= self.max_lots or lots % self.step:
                raise ValueError("Lots outside contract grid")
        return lots

    def size_down(self, budget_lots):
        number(budget_lots, nonnegative=True)
        with localcontext() as ctx:
            ctx.prec = 80
            value = grid(min(budget_lots, self.max_lots), self.step, ROUND_FLOOR)
            return value if value >= self.min_lots else ZERO


@dataclass(frozen=True)
class Fee:
    kind: str
    rate: Decimal
    minimum: Decimal
    cash_quantum: Decimal | None

    def __post_init__(self):
        if self.kind not in ("per_lot", "notional"):
            raise ValueError("Unknown fee kind")
        number(self.rate, nonnegative=True)
        number(self.minimum, nonnegative=True)
        if self.cash_quantum is not None:
            number(self.cash_quantum, positive=True)

    def charge(self, lots, units, fill_price):
        for x in (lots, units, fill_price):
            number(x, positive=True)
        with localcontext() as ctx:
            ctx.prec = 80
            raw = self.rate * lots if self.kind == "per_lot" else self.rate * lots * units * fill_price
            assessed = max(raw, self.minimum)
            posted = assessed if self.cash_quantum is None else grid(assessed, self.cash_quantum, ROUND_HALF_UP)
            return raw, posted


@dataclass(frozen=True)
class Band:
    """Inclusive upper lot threshold; symmetric hypothetical price increment."""
    upper: Decimal
    increment: Decimal

    def __post_init__(self):
        number(self.upper, positive=True)
        number(self.increment, nonnegative=True)


@dataclass(frozen=True)
class Scenario:
    name: str
    contract: Contract
    fee: Fee
    spread_multiplier: Decimal
    bands: tuple[Band, ...]

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Scenario name required")
        if not isinstance(self.contract, Contract) or not isinstance(self.fee, Fee):
            raise ValueError("Explicit contract and fee required")
        number(self.spread_multiplier, nonnegative=True)
        if not isinstance(self.bands, tuple) or not self.bands or not all(isinstance(b, Band) for b in self.bands):
            raise ValueError("Explicit immutable bands required")
        prev = ZERO
        for b in self.bands:
            self.contract.valid_lots(b.upper)
            if b.upper <= prev:
                raise ValueError("Bands must be increasing")
            prev = b.upper
        if prev != self.contract.max_lots:
            raise ValueError("Bands must cover maximum size")

    def fingerprint(self):
        c, f = self.contract, self.fee
        payload = ["v4-scenario-arithmetic-1", self.name, [str(x) for x in (c.units,c.tick,c.min_lots,c.step,c.max_lots)],
                   [f.kind,str(f.rate),str(f.minimum),None if f.cash_quantum is None else str(f.cash_quantum)],
                   str(self.spread_multiplier), [[str(b.upper),str(b.increment)] for b in self.bands]]
        return hashlib.sha256(json.dumps(payload, separators=(",",":")).encode()).hexdigest()

    def band(self, lots):
        self.contract.valid_lots(lots)
        return next(b for b in self.bands if lots <= b.upper)


@dataclass(frozen=True)
class Fill:
    profile: str
    side: int
    lots: Decimal
    quantity: Decimal
    decision_mid: Decimal
    price: Decimal
    delay: Decimal
    spread: Decimal
    adjustment: Decimal
    residual: Decimal
    rounding: Decimal
    raw_fee: Decimal
    posted_fee: Decimal

    @property
    def shortfall(self):
        with localcontext() as ctx:
            ctx.prec = 80
            return self.delay + self.spread + self.adjustment + self.residual + self.rounding


def scenario_fill(profile, side, lots, decision_mid, bid, ask, residual):
    """Pure arithmetic for already selected eligible quote; not a causal replay."""
    if not isinstance(profile, Scenario) or type(side) is not int or side not in (-1, 1):
        raise ValueError("Explicit scenario and valid side required")
    profile.contract.valid_lots(lots)
    for x in (decision_mid, bid, ask):
        number(x, positive=True)
    number(residual)
    if bid > ask:
        raise ValueError("Crossed quote")
    with localcontext() as ctx:
        ctx.prec = 80
        c = profile.contract
        q = lots * c.units
        m = (bid + ask) / 2
        b0 = ask if side == 1 else bid
        b1 = m + side * ((ask-bid)/2 * profile.spread_multiplier + profile.band(lots).increment)
        raw = b1 + side * residual
        if b1 <= ZERO or raw <= ZERO:
            raise ValueError("Nonpositive scenario price")
        price = grid(raw, c.tick, ROUND_CEILING if side == 1 else ROUND_FLOOR)
        if price <= ZERO:
            raise ValueError("Nonpositive grid price")
        fee_raw, fee_posted = profile.fee.charge(lots, c.units, price)
        signed_q = side * q
        return Fill(profile.fingerprint(), side, lots, q, decision_mid, price,
                    signed_q*(m-decision_mid), signed_q*(b0-m), signed_q*(b1-b0),
                    signed_q*(raw-b1), signed_q*(price-raw), fee_raw, fee_posted)


def roundtrip(entry, exit):
    """Matched full fills, one currency, no carry or other cash events."""
    if not isinstance(entry, Fill) or not isinstance(exit, Fill):
        raise ValueError("Matched fills required")
    if (entry.profile != exit.profile or entry.side != -exit.side
            or entry.lots != exit.lots or entry.quantity != exit.quantity):
        raise ValueError("Mismatched roundtrip")
    with localcontext() as ctx:
        ctx.prec = 80
        gross = entry.side * entry.quantity * (exit.price-entry.price)
        mid_gross = entry.side * entry.quantity * (exit.decision_mid-entry.decision_mid)
        fees = entry.posted_fee + exit.posted_fee
        shortfall = entry.shortfall + exit.shortfall
        if mid_gross - shortfall != gross:
            raise ValueError("Attribution mismatch")
        return {"decision_mid_gross":mid_gross, "fill_gross":gross,
                "price_shortfall":shortfall, "fees":fees, "net":gross-fees}
