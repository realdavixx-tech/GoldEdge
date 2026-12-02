# Oscillators, ranges and volatility

Read [notation and evidence](README.md) first. Each convention is an example. A trading use is E0 unless explicitly linked to an eligible empirical comparison. Sources and access are in the [bibliography](../sources.md).

<a id="in-013"></a>

### IN-013 · Relative strength index (RSI)

**Definition and timing.** G=RMA(max(ΔC,0)), L=RMA(max(−ΔC,0)); RSI=100G/(G+L). Zero losses with gains gives 100; both zero needs policy.

**Interpretation and application.** Relative magnitude of recent up and down changes. Can measure exhaustion in ranges or persistent pressure in trends.

**Sensitivity and rivals.** Wilder 14, 70/30 customary. An extreme can persist in a trend. Wilder averages respond more slowly than simple averages. Shares signed-return inputs with ROC. **Source:** [D01](../sources.md#d01); [D02](../sources.md#d02).

<a id="in-014"></a>

### IN-014 · Stochastic oscillator / Williams %R

**Definition and timing.** Fast %K=100(C−LLₙ)/(HHₙ−LLₙ); %D often SMA₃(%K). Williams %R=%K−100 for identical windows. Slow stochastic smooths %K first.

**Interpretation and application.** Location within the recent high-low range, useful for a range-state feature. A value near 100 indicates a close near the top.

**Sensitivity and rivals.** 14/3/3 common; one old extreme distorts scale. Smoothing delays turns. %R adds no independent observation when identical. Range contraction alone can change position. **Source:** [D01](../sources.md#d01).

<a id="in-015"></a>

### IN-015 · Stochastic RSI

**Definition and timing.** Apply min–max normalization to RSI: (RSI−minₙ RSI)/(maxₙ RSI−minₙ RSI). Multiply by 100 if using percentage display.

**Interpretation and application.** Detects oscillator extremes relative to its own history. Fast secondary signal in a slow price trend.

**Sensitivity and rivals.** 14/14 common. Extremely sensitive when RSI range is narrow. 0 and 1 can be reached during tiny moves. Compare raw RSI; this is a transformation of one feature. **Source:** [D01](../sources.md#d01).

<a id="in-016"></a>

### IN-016 · Commodity channel index (CCI)

**Definition and timing.** TP=(H+L+C)/3. CCI=(TP−SMAₙ(TP))/(0.015 meanₙ(abs(TPᵢ−current SMAₙ))).

**Interpretation and application.** Deviation from recent typical price scaled by mean absolute deviation. Describes trend strength or stretch, depending on market.

**Sensitivity and rivals.** 20 periods and ±100 common. Unbounded. A breakout and an exhaustion tag can generate identical readings. Shares normalization with a rolling z-score. Constant denominator invalid. **Source:** [D01](../sources.md#d01).

<a id="in-017"></a>

### IN-017 · True range / average true range (ATR) / NATR

**Definition and timing.** TR=max(H−L,abs(H−Cprev),abs(L−Cprev)). ATR=RMAₙ(TR), NATR=100 ATR/C for positive price.

**Interpretation and application.** Measures past movement including gaps, in price or percent. Useful for sizing and stop distance.

**Sensitivity and rivals.** 14 common. ATR rises after a shock. It cannot predict direction or cap gap loss. Splits and rolls create artificial gaps. Compare realized volatility, which squares returns. **Source:** [D01](../sources.md#d01); [D02](../sources.md#d02).

<a id="in-018"></a>

### IN-018 · Bollinger Bands, %B and bandwidth

**Definition and timing.** Center=SMAₙ(C), bands M±kσₙ(C); choose population or sample SD. %B=(C−lower)/(upper−lower), width=(upper−lower)/M.

**Interpretation and application.** Relative price and dispersion about a rolling mean. A squeeze is low width relative to its own prior distribution.

**Sensitivity and rivals.** 20/2 common. Trending price levels may widen bands even at stable return volatility. A touch can occur during trend continuation. No automatic normal-probability interpretation. %B duplicates level z-score. **Source:** [D03](../sources.md#d03).

<a id="in-019"></a>

### IN-019 · Keltner channel

**Definition and timing.** Modern version EMAₙ(C)±k ATRₘ. Define n,m and ATR method; original formulation differs.

**Interpretation and application.** Range envelope sensitive to gaps. A squeeze can compare Bollinger width to Keltner width on like units.

**Sensitivity and rivals.** 20-period EMA and two ATR typical. Slow ATR after volatility changes can invert a squeeze classification. Both envelopes use the same price stream; channel crossing says nothing by itself about net returns. **Source:** [D01](../sources.md#d01).

<a id="in-020"></a>

### IN-020 · Realized variance / volatility

**Definition and timing.** RV=Σ[log(Pⱼ/Pⱼ₋₁)]² over a completed interval. Realized volatility=√RV. Scale explicitly for horizon.

**Interpretation and application.** Ex-post quadratic movement proxy; lagged daily/weekly/monthly averages can forecast risk. Include overnight return separately when appropriate.

**Sensitivity and rivals.** Fine sampling inflates noise from spread bounce; coarse sampling misses variation. Annualization needs calendar and dependence assumptions. No sign information. Compare ATR and range estimators. **Source:** L2 S14.

<a id="in-021"></a>

### IN-021 · Parkinson range variance

**Definition and timing.** v=(ln H−ln L)²/(4 ln 2) per bar for strictly positive prices. Average variance over n bars before taking a square root.

**Interpretation and application.** Efficient use of intrabar extremes in an ideal continuous driftless diffusion. Descriptive estimator for active sessions.

**Sensitivity and rivals.** Ignores overnight jumps; bad ticks dominate. Efficiency depends on model, continuous observation and sampling. Neither Parkinson nor ATR gives the sequence of high and low. **Source:** [D14](../sources.md#d14).

<a id="in-022"></a>

### IN-022 · Rolling drawdown and Ulcer Index

**Definition and timing.** peakᵢ is the maximum of the n closes ending at i. dᵢ=100(Cᵢ/peakᵢ−1). UI=√meanₙ(dᵢ²).

**Interpretation and application.** Downside depth and persistence from a moving peak. Suitable for comparing smoothness of marked equity paths.

**Sensitivity and rivals.** 14 is a chart convention. Aging peaks can erase a drawdown without recovery. Close sampling omits intrabar loss. Compare max drawdown, which uses the single worst excursion. **Source:** [D01](../sources.md#d01).

<a id="in-023"></a>

### IN-023 · Choppiness Index

**Definition and timing.** 100 log[Σₙ TR/(HHₙ−LLₙ)]/log(n); n>1. Specify treatment of leading gap and zero range.

**Interpretation and application.** Path length versus occupied range. Used as a direction-neutral description of overlapping moves.

**Sensitivity and rivals.** 14 common. Bar aggregation changes path length radically. Gaps, tick errors and flat bars impair comparability. Related to ER with a different denominator and multidirectional range. **Source:** [D15](../sources.md#d15).

<a id="in-024"></a>

### IN-024 · Fibonacci levels / measured extensions

**Definition and timing.** For an up-leg A→B, retracement=B−f(B−A). Forward projection from pullback C is C+g(B−A); mirror down-legs.

**Interpretation and application.** Creates reproducible levels only after both swing endpoints are knowable. Typically used as pullback zones or exits.

**Sensitivity and rivals.** .382 and .618 common; .50 is conventional, not a Fibonacci ratio. Extensions 1.272 and 1.618 vary by platform. Swing selection dominates. Compare equally spaced placebo levels. **Source:** [D04](../sources.md#d04).

<a id="in-045"></a>

### IN-045 · True Strength Index (TSI)

**Definition and timing.** Let `ΔPₜ=Pₜ−Pₜ₋₁`. Using the same EMA definitions and seeds in numerator and denominator, `TSIₜ=100·EMA_s(EMA_r(ΔPₜ))/EMA_s(EMA_r(|ΔPₜ|))`. If the denominator is zero, the value is undefined; do not silently assign a directional extreme.

**Interpretation and application.** This is a twice-smoothed, normalized signed price-change oscillator. With nonnegative smoothing weights and a positive denominator it lies in [−100,100]. It can describe directional persistence or time an independently supported trend rule. It is not a second independent signal beside ROC, RSI or another transform of the same price changes.

**Sensitivity and rivals.** Both smoothing seeds, warm-up, order and denominator handling affect early values. Each EMA update is O(1), so the double smoother is O(1) per observation after initialization. Reversals appear late because of double smoothing; changing `r` and `s` changes both lag and search size. Kaufman's presented oscillator is a definition, not an independently validated edge. **Source:** [D45](../sources.md#d45), Ch. 9, p. 376.
