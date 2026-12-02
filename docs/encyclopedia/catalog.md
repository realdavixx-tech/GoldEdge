# Entry lookup by ID and alias

Click an ID for the full entry. Entries group close variants of the same calculation or rule. The [domain map](README.md) routes to the specialist modules. Namespace ENC persists across editions.

## Expected-return mechanisms

For return sources deduplicated across all twelve studies, use the [strategy mechanism index](STRATEGY_MECHANISM_INDEX.md). [GE-S012-01–10](study-012-strategy-matrix.md) routes to concrete one-leg residual, pairs, timing and execution changes. Their underlying strategy references retain their existing IDs.

REM-001–012 are mechanism records rather than additional strategies; see the [Study 008 expected-return matrix](study-008-mechanism-matrix.md) and its references to existing ST, MC, DV, BH and RK entries.

## Strategies

Metadata for each row: type=strategy family, status=illustrative, economic claim=E0, empirical eligibility=only the cited, screened population. The entry supplies instruments, clock, inputs, implementation and costs.

| ID | Strategy and alternate names | Module |
|---|---|---|
| [ST-001](strategies/price.md#st-001) | Moving-average crossover / dual MA trend | price |
| [ST-002](strategies/price.md#st-002) | Channel breakout / Donchian trend | price |
| [ST-003](strategies/price.md#st-003) | Trend pullback / buy the dip | price |
| [ST-004](strategies/price.md#st-004) | Opening range breakout / initial balance break | price |
| [ST-005](strategies/price.md#st-005) | Bollinger squeeze / volatility contraction breakout | price |
| [ST-006](strategies/price.md#st-006) | Range fade / Bollinger re-entry | price |
| [ST-007](strategies/price.md#st-007) | Horizontal support / resistance rejection | price |
| [ST-008](strategies/price.md#st-008) | Candlestick engulfing / two-bar reversal | price |
| [ST-009](strategies/price.md#st-009) | Hammer / pin bar / wick rejection | price |
| [ST-010](strategies/price.md#st-010) | Head and shoulders / neckline break | price |
| [ST-011](strategies/price.md#st-011) | Fibonacci retracement / extension target | price |
| [ST-012](strategies/price.md#st-012) | Inside bar / range compression continuation | price |
| [ST-013](strategies/auction.md#st-013) | ICT fair value gap / FVG retrace | auction |
| [ST-014](strategies/auction.md#st-014) | Order block / last opposing candle retest | auction |
| [ST-015](strategies/auction.md#st-015) | Liquidity sweep / stop run / Wyckoff spring or upthrust | auction |
| [ST-016](strategies/auction.md#st-016) | Break of structure / change of character / market structure shift | auction |
| [ST-017](strategies/auction.md#st-017) | Developing VWAP reversion / anchored VWAP reclaim | auction |
| [ST-018](strategies/auction.md#st-018) | Prior value-area rejection / auction rotation | auction |
| [ST-019](strategies/auction.md#st-019) | Footprint absorption / delta divergence | auction |
| [ST-020](strategies/auction.md#st-020) | Passive spread capture / two-sided market making | auction |
| [ST-021](strategies/relative.md#st-021) | Cross-sectional momentum / relative strength ranking | relative |
| [ST-022](strategies/relative.md#st-022) | Time-series momentum / absolute momentum | relative |
| [ST-023](strategies/relative.md#st-023) | Pairs trading / statistical convergence | relative |
| [ST-024](strategies/relative.md#st-024) | Value tilt / fundamental relative value | relative |
| [ST-025](strategies/relative.md#st-025) | Commodity curve carry / backwardation tilt | relative |
| [ST-026](strategies/relative.md#st-026) | FX carry / forward premium | relative |
| [ST-027](strategies/relative.md#st-027) | Crypto funding basis / cash-and-carry | relative |
| [ST-028](strategies/relative.md#st-028) | Event surprise / news drift | relative |
| [ST-029](strategies/relative.md#st-029) | Calendar / turn-of-month exposure | relative |
| [ST-030](strategies/relative.md#st-030) | Intermarket residual / macro relative value | relative |
| [ST-031](strategies/derivatives.md#st-031) | Covered call / buy-write | derivatives |
| [ST-032](strategies/derivatives.md#st-032) | Long straddle / long event volatility | derivatives |
| [ST-033](strategies/derivatives.md#st-033) | Delta-hedged volatility trading / gamma scalping | derivatives |
| [ST-034](strategies/derivatives.md#st-034) | Protective put / portfolio insurance | derivatives |
| [ST-035](strategies/derivatives.md#st-035) | Volatility targeting / inverse-risk allocation | derivatives |
| [ST-036](strategies/derivatives.md#st-036) | Cointegrated futures calendar spread / term-structure relative value | derivatives |
| [ST-037](strategies/systematic.md#st-037) | Sector-neutral machine-learned ranking / stock selection | systematic |
| [ST-038](strategies/systematic.md#st-038) | Regime-conditioned allocation / filtered state switching | systematic |
| [ST-039](strategies/systematic.md#st-039) | Portfolio rebalancing bands / no-trade region | systematic |
| [ST-040](strategies/systematic.md#st-040) | Cash–futures basis / index arbitrage | systematic |
| [ST-041](strategies/systematic.md#st-041) | Bull call spread / debit vertical | systematic |
| [ST-042](strategies/systematic.md#st-042) | Inventory-aware intraday index hedge / overlay | systematic |
| [ST-043](strategies/price.md#st-043) | One-day shock reversal / opening-gap fade | price |
| [ST-044](strategies/price.md#st-044) | Adaptive, volatility-normalized intraday breakout | price |

## Indicators

Metadata for each row: type=indicator, formula=E1 within convention, standalone trading efficacy=unverified. Compare variants only after aligning window, sign, clock and price source.

| ID | Indicator and related names | Module |
|---|---|---|
| [IN-001](indicators/trend.md#in-001) | Simple moving average (SMA) | trend |
| [IN-002](indicators/trend.md#in-002) | Exponential moving average (EMA) | trend |
| [IN-003](indicators/trend.md#in-003) | Weighted and Hull moving averages (WMA/HMA) | trend |
| [IN-004](indicators/trend.md#in-004) | Kaufman efficiency ratio and adaptive MA (ER/KAMA) | trend |
| [IN-005](indicators/trend.md#in-005) | Moving average convergence divergence (MACD) | trend |
| [IN-006](indicators/trend.md#in-006) | Rate of change and price momentum (ROC) | trend |
| [IN-007](indicators/trend.md#in-007) | Donchian / price channel | trend |
| [IN-008](indicators/trend.md#in-008) | Directional movement, DI and ADX | trend |
| [IN-009](indicators/trend.md#in-009) | Aroon | trend |
| [IN-010](indicators/trend.md#in-010) | Ichimoku | trend |
| [IN-011](indicators/trend.md#in-011) | Classical floor pivots | trend |
| [IN-012](indicators/trend.md#in-012) | Parabolic SAR | trend |
| [IN-013](indicators/oscillators.md#in-013) | Relative strength index (RSI) | oscillators |
| [IN-014](indicators/oscillators.md#in-014) | Stochastic oscillator / Williams %R | oscillators |
| [IN-015](indicators/oscillators.md#in-015) | Stochastic RSI | oscillators |
| [IN-016](indicators/oscillators.md#in-016) | Commodity channel index (CCI) | oscillators |
| [IN-017](indicators/oscillators.md#in-017) | True range / average true range (ATR) / NATR | oscillators |
| [IN-018](indicators/oscillators.md#in-018) | Bollinger Bands, %B and bandwidth | oscillators |
| [IN-019](indicators/oscillators.md#in-019) | Keltner channel | oscillators |
| [IN-020](indicators/oscillators.md#in-020) | Realized variance / volatility | oscillators |
| [IN-021](indicators/oscillators.md#in-021) | Parkinson range variance | oscillators |
| [IN-022](indicators/oscillators.md#in-022) | Rolling drawdown and Ulcer Index | oscillators |
| [IN-023](indicators/oscillators.md#in-023) | Choppiness Index | oscillators |
| [IN-024](indicators/oscillators.md#in-024) | Fibonacci levels / measured extensions | oscillators |
| [IN-025](indicators/volume.md#in-025) | Session VWAP / anchored VWAP | volume |
| [IN-026](indicators/volume.md#in-026) | On-balance volume (OBV) | volume |
| [IN-027](indicators/volume.md#in-027) | Accumulation/distribution line and Chaikin money flow | volume |
| [IN-028](indicators/volume.md#in-028) | Money Flow Index (MFI) | volume |
| [IN-029](indicators/volume.md#in-029) | Volume profile, volume POC and value area | volume |
| [IN-030](indicators/volume.md#in-030) | TPO / Market Profile | volume |
| [IN-031](indicators/volume.md#in-031) | Footprint delta and cumulative volume delta (CVD) | volume |
| [IN-032](indicators/volume.md#in-032) | Depth imbalance / microprice | volume |
| [IN-033](indicators/volume.md#in-033) | Order-flow imbalance (OFI) | volume |
| [IN-034](indicators/volume.md#in-034) | Amihud illiquidity proxy | volume |
| [IN-035](indicators/breadth.md#in-035) | Advance–decline line / breadth | breadth |
| [IN-036](indicators/breadth.md#in-036) | Percentage above moving average | breadth |
| [IN-037](indicators/breadth.md#in-037) | Relative volume / time-of-day RVOL | breadth |
| [IN-038](indicators/breadth.md#in-038) | Force Index | breadth |
| [IN-039](indicators/breadth.md#in-039) | Vortex indicator | breadth |
| [IN-040](indicators/breadth.md#in-040) | TRIX | breadth |
| [IN-041](indicators/breadth.md#in-041) | Open interest and change in OI | breadth |
| [IN-042](indicators/breadth.md#in-042) | Curve slope / annualized basis | breadth |
| [IN-043](indicators/breadth.md#in-043) | Implied move from straddle premium | breadth |
| [IN-044](indicators/breadth.md#in-044) | IV skew / risk reversal | breadth |
| [IN-045](indicators/oscillators.md#in-045) | True Strength Index (TSI) | oscillators |

## Financial machine learning methodology

[ENC:FML-001–017](study-009-methodology-matrix.md) covers the observation clock, targets, dependence, search and validation, feature diagnostics, sizing and computational constraints.

## Practical systematic strategies

[GE-S010-01–30 strategy lookup](study-010-strategy-matrix.md) preserves the book’s numbers and exact names. [Fast and safer mean reversion](study-010-strategy-cards.md#ge-s010-26), [relative-value spreads and triplets](study-010-strategy-cards.md#ge-s010-28), [normalised trend and cross-sectional momentum](study-010-strategy-cards.md#ge-s010-17), [breakout, acceleration and skew](study-010-strategy-cards.md#ge-s010-21), and [risk-state scaling](study-010-strategy-cards.md#ge-s010-13) link to implementation cards. The [granularity-aware allocation card](study-010-strategy-cards.md#ge-s010-25) documents tracking error and turnover separately from alpha.

## Intermarket research mechanisms

[GE-S011-01–15](study-011-intermarket-matrix.md) indexes gold and USD, session-linked currency and equity information, timed hedge flows, rate surprises and structural controls. Retrieve the [causal claim comparison](study-011-strategy-cards.md#read-this-distinction-before-implementing), [clock-level acquisition and execution limits](study-011-applicability.md) and [Astra mechanism pool](study-011-astra-handoff.md).
