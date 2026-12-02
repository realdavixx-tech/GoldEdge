# Trend, direction and levels

Read [notation and evidence](README.md) first. Each convention is an example. A trading use is E0 unless explicitly linked to an eligible empirical comparison. Sources and access are in the [bibliography](../sources.md).

<a id="in-001"></a>

### IN-001 · Simple moving average (SMA)

**Definition and timing.** Mₙ=ΣC/n over n completed bars. A linear ramp is delayed by (n−1)/2 bars.

**Interpretation and application.** Use a centered price difference C−Mₙ or a fast/slow comparison to describe trend. Average reduces one-bar noise.

**Sensitivity and rivals.** 20, 50 and 200 bars are chart conventions. Long windows react late after turns. It cannot distinguish a shock from drift. Similar to EMA; Mₙ changes by (Cₜ−Cₜ₋ₙ)/n. **Source:** [D01](../sources.md#d01).

<a id="in-002"></a>

### IN-002 · Exponential moving average (EMA)

**Definition and timing.** Eₜ=αCₜ+(1−α)Eₜ₋₁, often α=2/(n+1). Seed with first n-bar SMA or specify warmup.

**Interpretation and application.** Recent prices receive geometric weights. Use lagged slope as a trend feature on evenly spaced closes.

**Sensitivity and rivals.** 12 and 26 appear in MACD. Smaller α damps noise but increases lag. Irregular sampling changes clock time. Contains the same input as SMA. **Source:** [D01](../sources.md#d01).

<a id="in-003"></a>

### IN-003 · Weighted and Hull moving averages (WMA/HMA)

**Definition and timing.** Wₙ=ΣjCₜ₋ₙ₊ⱼ/Σj, j=1…n. Hull= WMA(round(√n), 2WMA(round(n/2),C)−WMA(n,C)); fix rounding.

**Interpretation and application.** Linear weighting favors recent prices. Subtracting the slow average makes Hull turn earlier on ramps. Suitable as a smoother for trend slope.

**Sensitivity and rivals.** A 16-bar example yields 8- and 4-bar inner and outer scales. Negative effective weights can overshoot even within a range. Compare to EMA at matched noise. **Source:** [D01](../sources.md#d01).

<a id="in-004"></a>

### IN-004 · Kaufman efficiency ratio and adaptive MA (ER/KAMA)

**Definition and timing.** For n completed price changes, `ERₜ=|Cₜ−Cₜ₋ₙ| / Σᵢ₌₀ⁿ⁻¹|Cₜ₋ᵢ−Cₜ₋ᵢ₋₁|`. Let `αfast=2/(fast+1)` and `αslow=2/(slow+1)`; `SCₜ=[ERₜ(αfast−αslow)+αslow]²`; `KAMAₜ=KAMAₜ₋₁+SCₜ(Cₜ−KAMAₜ₋₁)`. The denominator uses n lagged absolute changes, and the update is known only after Cₜ is complete.

**Interpretation and application.** ER measures direct displacement per unit traveled path, usually 0–1 for finite real prices. Adaptive smoothing accelerates in a straight path and slows when reversals cancel net movement. It is a path-state descriptor; it does not forecast sign or measure volume/volatility. KAMA filters price with that state-dependent coefficient.

**Sensitivity and rivals.** 10/2/30 is Kaufman's conventional example, not a GoldEdge setting. Declare the seed and warm-up. If the denominator is zero, the ratio is undefined: the library's default is abstain/hold a defined prior state, rather than silently retain ER=1 (the book's printed code initializes ER to one and only recalculates for nonzero path length). A single jump can yield high ER; choppy turns can leave long lag. Naive rolling ER is O(n) per bar; a maintained absolute-change sum is O(1) amortized. It contains no participant information and overlaps with Choppiness and directional-movement filters. Under `EMA span=2/α−1`, the conventional slow coefficient after squaring is about 0.00416, or roughly a 479-bar equivalent; the book's “about 900 periods” analogy depends on a different span convention and is not an exact identity. **Source:** [D01](../sources.md#d01); Kaufman [D45](../sources.md#d45), Ch. 17, pp. 732–735.

<a id="in-005"></a>

### IN-005 · Moving average convergence divergence (MACD)

**Definition and timing.** Line=EMA₁₂−EMA₂₆, signal=EMA₉(line), histogram=line−signal.

**Interpretation and application.** Multi-horizon trend differential. Zero crossing equals an EMA cross. Histogram shows change relative to a smoothed differential.

**Sensitivity and rivals.** Nested smoothers induce serial correlation. More responsive periods whipsaw. Raw units depend on price. PPO=100(fast−slow)/slow helps comparison for positive prices. **Source:** [D01](../sources.md#d01).

<a id="in-006"></a>

### IN-006 · Rate of change and price momentum (ROC)

**Definition and timing.** ROCₙ=100(Cₜ/Cₜ₋ₙ−1); difference momentum=Cₜ−Cₜ₋ₙ. No smoothing other than horizon.

**Interpretation and application.** Measures own-price displacement from one historical point. Suitable for time-series direction or cross-sectional ranking when adjusted consistently.

**Sensitivity and rivals.** 12 bars is a convention. Endpoints dominate and the window rolls abruptly. Log returns require positive prices. Split events and futures rolls confound ranks. Compare SMA slope. **Source:** [D01](../sources.md#d01); S04; L2 S08–09.

<a id="in-007"></a>

### IN-007 · Donchian / price channel

**Definition and timing.** U=max H and L*=min L of n previous bars. Exclude the decision bar when asking whether it breached the boundary.

**Interpretation and application.** Levels summarize prior extremes. A systematic breakout needs a first executable price after the qualifying event.

**Sensitivity and rivals.** 20 bars is common. One outlier can pin a boundary for n bars; expiration can create an apparent shift. Compare stochastic position; activity at an extreme does not reveal resting orders. **Source:** [D01](../sources.md#d01); L2 S12–13.

<a id="in-008"></a>

### IN-008 · Directional movement, DI and ADX

**Definition and timing.** u=Hₜ−Hₜ₋₁, d=Lₜ₋₁−Lₜ. +DM=u if u>max(d,0), else 0; −DM analogous. DI±=100 RMA(DM±)/RMA(TR). DX=100 abs(DI+−DI−)/(DI++DI−); ADX=RMA(DX).

**Interpretation and application.** ADX measures dominance of directional ranges, regardless of sign. Use DI sign separately; a falling market can have rising ADX.

**Sensitivity and rivals.** Wilder n=14, RMA smoothing α=1/n. Double smoothing delays regime transitions. Cutoffs 20/25 are conventions. Compare ER and range breakout; zero range requires a rule. **Source:** [D01](../sources.md#d01); [D02](../sources.md#d02).

<a id="in-009"></a>

### IN-009 · Aroon

**Definition and timing.** Up=100(n−age of most recent n+1-bar high)/n; Down analogous for low; ages 0…n. Other vendors differ at endpoints.

**Interpretation and application.** Measures recency of extremes. Up−Down is positive when highs are newer. Useful in persistent moves.

**Sensitivity and rivals.** 25 bars is common. An immaterial one-tick high resets age. Flat repeated highs depend on tie policy. Strong overlap with Donchian; contains no size of move. **Source:** [D01](../sources.md#d01).

<a id="in-010"></a>

### IN-010 · Ichimoku

**Definition and timing.** T=(HH₉+LL₉)/2, K=(HH₂₆+LL₂₆)/2. Plot A=(T+K)/2 and B=(HH₅₂+LL₅₂)/2 26 bars forward. Lagging line displays today's close 26 bars back.

**Interpretation and application.** Midranges at three scales describe location versus historical balance. For today's plotted cloud use A,B computed 26 bars previously.

**Sensitivity and rivals.** 9/26/52 convention assumes a bar convention. A backward-plotted close was unavailable on its displayed date. Channels share the same highs/lows; forward drawing does not forecast future values. **Source:** [D01](../sources.md#d01).

<a id="in-011"></a>

### IN-011 · Classical floor pivots

**Definition and timing.** From previous complete session: P=(H+L+C)/3, R1=2P−L, S1=2P−H, R2=P+H−L, S2=P−H+L.

**Interpretation and application.** Preknown daily reference levels used to define approach, touch, break or rejection. Suitable for sessioned markets.

**Sensitivity and rivals.** Session/settlement convention dominates. Static all session; ignores new participation. Other pivot recipes change targets. Compare round or randomly shifted levels. S02 studied separately supplied dealer levels. **Source:** [D01](../sources.md#d01); [D45](../sources.md#d45), Ch. 15, p. 629; S02.

<a id="in-012"></a>

### IN-012 · Parabolic SAR

**Definition and timing.** Within trend SARnext=SAR+AF(EP−SAR), EP is running trend extreme. Typical AF starts .02, rises .02 per new extreme up to .20. For longs clamp to prior two lows; reverse on penetration, restart from old extreme; mirror shorts.

**Interpretation and application.** Accelerating trailing stop tightens a profitable trend. Define update/trigger order and initialization explicitly.

**Sensitivity and rivals.** Ranging prices cause repeated reversals. Gaps can cross the stop. Output depends on path and quote convention. ATR trail is a simpler rival. Neither is a guaranteed fill. **Source:** [D01](../sources.md#d01); [D02](../sources.md#d02).
