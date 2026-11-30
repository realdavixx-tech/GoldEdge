# Market breadth, participation and derivative state

Read [notation and evidence](README.md) first. Each convention is an example. A trading use is E0 unless explicitly linked to an eligible empirical comparison. Sources and access are in the [bibliography](../sources.md).

<a id="in-035"></a>

### IN-035 · Advance–decline line / breadth

**Definition and timing.** Given a point-in-time universe count advances A and declines D versus previous adjusted close. ADₜ=ADₜ₋₁+A−D. Track unchanged and missing separately.

**Interpretation and application.** Shows participation in index moves, useful for distinguishing a few large constituents from a widespread move.

**Sensitivity and rivals.** Daily is conventional; cumulative start arbitrary. New listings and survivorship can dominate. Equal count differs from cap-weighted index. Compare fraction positive or equal-weight return. **Source:** [D01](../sources.md#d01); S09 for factor exposure only.

<a id="in-036"></a>

### IN-036 · Percentage above moving average

**Definition and timing.** Bₙ=100×count(Cᵢ>SMAₙ,ᵢ)/count(eligible issues). Require complete trailing history; predefine minimum coverage.

**Interpretation and application.** Breadth at one investment horizon; measures prevalence of uptrends. Can accompany an index-level trend screen.

**Sensitivity and rivals.** 50/200 days common. Slow smoothers delay response. Membership, sector weights and missing histories matter. Adds cross-sectional input beyond index SMA, shares trend exposure with A/D line. **Source:** [D01](../sources.md#d01).

<a id="in-037"></a>

### IN-037 · Relative volume / time-of-day RVOL

**Definition and timing.** RVOL=volume in current completed bucket / mean volume of same bucket over last n eligible sessions. Cumulative variant must compare identical elapsed times.

**Interpretation and application.** Describes unusual participation, useful for execution scheduling and event stratification. On different denominators the same print yields different ratios.

**Sensitivity and rivals.** 20 prior sessions illustrative. Auctions, half-days and splits contaminate averages; median denominator is a different convention. Volume alone is unsigned and local to venue. Compare raw clock percentile. **Source:** [D01](../sources.md#d01); [D25](../sources.md#d25).

<a id="in-038"></a>

### IN-038 · Force Index

**Definition and timing.** FI₁=Vₜ(Cₜ−Cₜ₋₁), often EMA-smoothed. Units are quantity×price. Fix currency, split treatment and trade size convention.

**Interpretation and application.** Combines direction, move size and volume. A potential pressure feature where true volume exists.

**Sensitivity and rivals.** 13-period EMA common. Smoothing lags shocks. Large nominal prices or activity dominate comparisons, and all volume receives the close-to-close sign. Compare raw return and volume separately. **Source:** [D01](../sources.md#d01); [D31](../sources.md#d31).

<a id="in-039"></a>

### IN-039 · Vortex indicator

**Definition and timing.** VM+=abs(Hₜ−Lₜ₋₁), VM−=abs(Lₜ−Hₜ₋₁); VI±=ΣₙVM±/ΣₙTR. Direction proxy from difference or cross.

**Interpretation and application.** Compares cross-bar directional range; used to flag persistent moves and trend transitions.

**Sensitivity and rivals.** 14 periods common. Gap-dominated activity can make crosses misleading. Summation can change on expiry of old moves. Compare Wilder DI, which uses different extremes but much the same information. **Source:** [D01](../sources.md#d01).

<a id="in-040"></a>

### IN-040 · TRIX

**Definition and timing.** Take three consecutive EMAs of close with common n; TRIX=100(E³ₜ/E³ₜ₋₁−1). Optional extra signal EMA.

**Interpretation and application.** Derivative of a heavily smoothed price level. Used for longer trend change or a slow momentum feature.

**Sensitivity and rivals.** 15-period convention. Triple filtering increases startup and turning delay. Near-zero filtered levels make ratios unstable. Compare EMA slope and MACD; no new external information. **Source:** [D01](../sources.md#d01).

<a id="in-041"></a>

### IN-041 · Open interest and change in OI

**Definition and timing.** Outstanding contracts after position netting under the venue definition. ΔOI=OIₜ−OIₜ₋₁. An opening long against opening short adds one contract; closing against opening can leave OI unchanged.

**Interpretation and application.** Describes outstanding commitments rather than turnover. Compare with volume or curve by expiry to understand roll migration.

**Sensitivity and rivals.** Often published at settlement. Publication latency can span sessions. Aggregate across contracts only with a dated rule. An OI rise does not reveal bullish net market-wide positioning. **Source:** [D23](../sources.md#d23) for expiry context; MC-007.

<a id="in-042"></a>

### IN-042 · Curve slope / annualized basis

**Definition and timing.** For positive prices at two maturities define c=ln(Fnear/Ffar)/(Tfar−Tnear); or spot-futures basis ln(F/S)/τ. State sign and time units explicitly.

**Interpretation and application.** Measures term structure rather than price momentum. Funding, storage, dividends and delivery value affect interpretation. Supports a dated carry exposure feature.

**Sensitivity and rivals.** Nearby slopes jump near expiry; avoid logs on negative prices. Seasonal term structures require month matching. Rates sensitivities vary by asset. Compare spot displacement separately. **Source:** [D13](../sources.md#d13)/[D18](../sources.md#d18); S05.

<a id="in-043"></a>

### IN-043 · Implied move from straddle premium

**Definition and timing.** For same strike/expiry call premium c and put p, expiry break-even distances from strike are c+p on either side ignoring costs/funding. (c+p)/S expresses this amount as fraction of spot.

**Interpretation and application.** A quick scale for option price around an event. It is a traded premium, not a physical expected absolute return or a confidence interval.

**Sensitivity and rivals.** Choice of quote side and strike drives estimate. Stale/wide marks, time remaining, skew and early exercise distort comparisons. Compare IV√T using consistent annualization. **Source:** [D20](../sources.md#d20)–22; Q03.

<a id="in-044"></a>

### IN-044 · IV skew / risk reversal

**Definition and timing.** Example RR₂₅=IV(25-delta call)−IV(25-delta put) at same expiry and specified delta convention. Alternative definitions reverse sign. Do not mix spot and forward delta.

**Interpretation and application.** Measures the relative prices of convexity across tails. Used to characterize hedging demand and exposure differences across expiries.

**Sensitivity and rivals.** 25-delta convention illustrative. Interpolated sparse strikes, moneyness drift and wide wings create false changes. Skew alone cannot identify who bought protection or expected direction. Compare ATM IV and term structure. **Source:** [D22](../sources.md#d22); DV-005.
