"""Experimental native vectorized prices for fixed HYP-002 scenarios.

Uses Polars' native integer kernels for bounded exact grid prices. Original
Decimal semantics for exceptional rows. No historical archive or ledger access.
This is a price preparation component, not a complete execution engine.
"""
import math
from .execution import check
from .grid_replay import SCALE, MAX_PRICE
from .fast_replay import rounded_price, widened_prices


def prepare_prices(bids, asks, stress=False):
    """Return adjusted bid/ask and adverse buy/sell prices for each quote.

    Input sequences must be equally sized, finite positive noncrossed quotes.
    Off-grid, out-of-bound and unsupported widened quotes use Decimal.
    Native calculations are exact integer operations before float conversion.
    """
    import polars as pl
    check(type(stress) is bool, "Invalid scenario")
    check(len(bids) == len(asks), "Price length mismatch")
    df = pl.DataFrame({"bid": bids, "ask": asks}, schema={"bid": pl.Float64, "ask": pl.Float64})
    bad = df.select((pl.col("bid").is_null() | pl.col("ask").is_null() |
        ~pl.col("bid").is_finite() | ~pl.col("ask").is_finite() |
        (pl.col("bid") <= 0) | (pl.col("ask") < pl.col("bid"))).any()).item()
    check(not bad, "Invalid quote prices")
    # Guard before integer conversion; large off-grid rows cannot overflow.
    for side in ("bid", "ask"):
        df = df.with_columns(
            pl.when(pl.col(side) <= MAX_PRICE).then(pl.col(side)).otherwise(0.0)
            .mul(SCALE).round(0).cast(pl.Int64).alias(side + "_u"))
    b, a = pl.col("bid_u"), pl.col("ask_u")
    valid = ((pl.col("bid") <= MAX_PRICE) & (pl.col("ask") <= MAX_PRICE) &
             (pl.col("bid") == b / SCALE) & (pl.col("ask") == a / SCALE))
    if stress:
        valid = valid & ((a-b)%2 == 0)
        half = (a-b)//2
        b, a = b-half, a+half
        # Match the reference's grid_price fallback when widening goes
        # outside its accepted positive bounded domain.
        valid = valid & (b > 0) & (a <= int(MAX_PRICE*SCALE))
    shift = 200 if stress else 100
    df = df.with_columns(valid.alias("native"),
        (b/SCALE).alias("adjusted_bid"), (a/SCALE).alias("adjusted_ask"),
        (((a+shift+19)//20)/100).alias("buy"),
        (((b-shift)//20)/100).alias("sell"))
    # Polars division by constants can use reciprocal multiplication.
    # Preserve Python's exact correctly rounded float semantics using integer
    # output columns and conversion in Python, not trusting native float output.
    df = df.with_columns(b.alias("ab_u"),a.alias("aa_u"),
        ((a+shift+19)//20).alias("buy_c"),((b-shift)//20).alias("sell_c"))
    out=[]
    native=0
    slip=.10 if stress else .05
    for row in df.select("bid","ask","native","ab_u","aa_u","buy_c","sell_c").iter_rows():
        bid,ask,ok,bu,au,bc,sc=row
        # Revalidate grid using Python division, not native float equality.
        # Native false negatives go through Decimal. No approximate inputs.
        if ok:
            bi=round(bid*SCALE)
            ai=round(ask*SCALE)
            ok=(bid==bi/SCALE and ask==ai/SCALE)
        if ok:
            adj_b,adj_a=bu/SCALE,au/SCALE
            buy,sell=bc/100,sc/100
            native+=1
        else:
            adj_b,adj_a=widened_prices(bid,ask,2) if stress else (bid,ask)
            buy=rounded_price(adj_a,1,slip,.01)
            sell=rounded_price(adj_b,-1,slip,.01)
        check(math.isfinite(adj_b) and math.isfinite(adj_a) and
              0<adj_b<=adj_a, "Invalid adjusted quote")
        out.append((adj_b,adj_a,buy,sell))
    return out,native


def reference_prices(bids,asks,stress=False):
    slip=.10 if stress else .05
    out=[]
    for b,a in zip(bids,asks,strict=True):
        if stress:
            b,a=widened_prices(b,a,2)
        out.append((b,a,rounded_price(a,1,slip,.01),rounded_price(b,-1,slip,.01)))
    return out
