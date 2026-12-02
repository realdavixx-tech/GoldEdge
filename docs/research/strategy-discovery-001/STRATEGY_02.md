# 02 · US100 hedging demand before the cash close

**CONDITIONAL.** A trader hedging a short-convexity exposure must buy more index exposure as the market rises and sell as it falls. A daily-reset leveraged fund has a related end-of-day mandate. For a frictionless fund starting at assets V and leverage L, after an index move r the change needed in underlying dollar exposure to restore leverage is approximately V L(L−1)r, before subscriptions or redemptions. This is procyclical for L>1 or L<0. We do not observe aggregate gamma, hedge ratios, fund assets or flows. The test is whether the *clock* at which residual demand must finish makes an already public price move predictive. A small trader could capture a fraction if mandates bind even after other traders anticipate them. Flexible hedging times, offsetting investor flows, long dealer gamma or competition can erase or reverse it.

## Prediction and clock

Use USATECH.IDX/USD quotes only, with the historical Nasdaq regular-session calendar in America/New_York. Target the index CFD, mapped separately to US100.cash. Use a standard full 09:30–16:00 session with a preceding exchange session that also closed at 16:00. Weekends can intervene. Early closes, late opens and the first discovery session with no in-partition predecessor are explicit zero opportunities. Never replace a missing prior session with the last available price. Previous close is the CFD midpoint immediately *before* 16:00, not the Nasdaq auction print. Prices include the overnight repricing as a signal, with no overnight position.

For decision D=15:30 and previous close P, define r=(M_D−M_P)/M_P and d=sign(r). Strict-prior age ≤10s for every boundary used. Zero return, nonpositive widths, current raw spread >2.00 points, absent comparable anchors, or a calendar exclusion means flat. The two-point ceiling is a proposed 1-lot maximum displayed spread budget of $2, fixed without fitting. Strength |r| is unlevered. Larger prior moves should imply greater signed late pressure on average. No fitted slope, normalization sample or threshold on |r|. At matched clock and size, d times the post-fill move should be positive enough to pay for both sides.

Enter at first eligible quote after 15:30 by the [common contract](DATA_AND_EXECUTION_FEASIBILITY.md). Request liquidation at **15:59**, keeping an operational minute before the cash close. The 29-minute target gives up any price achievable only at the closing auction. Stops and targets are disabled in this fixed-exposure price-pressure probe. A nonpositive realized move after costs or an effect concentrated in the omitted auction minute ends the case. One lot at $1/point, fixed on $100,000, no overnight intent, leverage scaling, re-entry or second position. Forced late exits remain visible. Distinguish the scheduled exit from the realized maximum exposure after a gap.

```text
for each weekday:
    resolve dated cash calendar and exact previous scheduled session
    check prior-close and today's strict-prior anchors and policy masks
    at 15:30: read original midpoints, width and sign of r
    if missing, wide, zero sign or closed: record flat reason
    else: use one 1.00-lot market order in direction d
    cancel any unfilled entry after its 30s service window
    if filled: mark each quote, liquidate at first eligible quote after 15:59 plus latency
    record carry, missed or post-close fill explicitly
```

The proposed timestamp qualification must include the earlier-clock comparators' anchors in the [feasibility matrix](DATA_AND_EXECUTION_FEASIBILITY.md). Source timing in overnight gaps neither implies the cash profile is fit nor requires filling those gaps.

## Invented trade tickets

Hypothetical USD contract multiplier 1, lot grid .01. All rows use previous mid 10000.00, unrounded simple return, valid anchors, first on-time quotes, flat intraday financing. For the base *scenario* add .25 index point adverse per side and $.50/lot commission per side. These are engineering assumptions, independent of the actual index fee group. The raw entry quote equals the decision quote here only to isolate costs.

| Ticket | Decision bid/ask and signal | Entry → exit | Cash result including $1 round-trip fee |
|---|---|---|---:|
| Long | 10099.40/10100.60, M=10100, r=+.0100 | Buy 1 at 10100.85. Exit 10111.40/10112.60, sell 10111.15 | 10.30−1 = **$9.30** |
| Short | 9899.40/9900.60, M=9900, r=−.0100 | Sell 1 at 9899.15. Exit 9887.40/9888.60, buy 9888.85 | 10.30−1 = **$9.30** |
| Losing short | Same −1% signal | Sell 9899.15. Exit 9911.40/9912.60, buy 9912.85 | −13.70−1 = **−$14.70** |
| Flat | 10098.50/10101.50, M=10100, r=+.0100, width 3>2 | Zero lots, no fills or fees | **$0** |

For the $1.20 width, break-even is 2.70 index points base or 5.40 stress, before extra grid or latency movement. At the example's 100-point signed move, the last 29 minutes would need to deliver over 5.4% of that move just to pay stress friction. No source establishes that fraction for this CFD.

## Evidence and decisive alternatives

Baltussen, Da, Lammers and Martens compare prior-close-to-last-half-hour-start with the opening return, then predict the final half-hour. Their international futures sample includes Nasdaq-100 futures from 12 April 1996 to 1 May 2020. Main portfolio trading results omit transaction costs. A separate one-tick S&P futures illustration is a different instrument. Gao et al. use SPY, 1993–2013, and a previous-close-to-10:00 predictor. Their spread analysis benefits from a closing clearing price that the CFD cannot claim. The former study favors cumulative pre-close return over the opening component in pooled equity futures. These are related original studies, with overlapping markets and dates. Neither validates a post-latency, pre-auction Nasdaq CFD trade. [Baltussen et al., §§3.2–3.5 and Appendix A](https://www3.nd.edu/~zda/intramom.pdf) · [Gao et al.](https://profiles.wustl.edu/en/publications/market-intraday-momentum/) · [Authors' earlier cost analysis, §5.2](https://c.mql5.com/forextsd/forum/173/intraday_momentum_-_the_first_half-hour_return_predicts_the_last_half-hour_return.pdf)

Ivanov and Lenkey's June 2006–May 2014 U.S. equity ETF analysis finds flows offset a substantial portion of mechanically estimated rebalancing and little incremental late-day price impact after controls. The relevant comparison concerns within-day flow impact, without a CFD cost test. Attributing a positive estimate solely to leveraged ETFs would overstate what price data identify. [Federal Reserve authors' paper](https://www.federalreserve.gov/econresdata/feds/2014/files/2014106pap.pdf) · [GoldEdge return mechanisms](../../encyclopedia/study-008-mechanism-matrix.md)

Use matched long, flat and sign placebo. On identical eligible late trades compare sign(M_10:00−M_P) and sign(M_15:30−M_15:00) as simpler predictors. An earlier-clock placebo uses *its own* available sign(M_14:30−M_P), executes 14:30 to 14:59 under identical costs. No 15:30 input can enter it. Require positive incremental net versus each, including on days where rival directions differ where applicable. Ordinary positive index beta, correlated afternoon trend or a good liquidation benchmark for an existing position does not justify this extra round trip. Qualification, sample, full-family inference, concentration and headroom gates are in the [validation plan](VALIDATION_PLAN.md).
