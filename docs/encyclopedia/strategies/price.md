# Price, trend and range strategies

[Catalog conventions](README.md) govern availability, entry timing, sizing, exits and evidence. Each rule below is one reproducible example of a family. Controls and empirical boundaries are part of the entry.

<a id="st-001"></a>

### ST-001 · Moving-average crossover / dual MA trend

**Idea and practitioner use.** Underreaction or persistent hedging may sustain moves. Traders hold the prevailing direction until the fast average crosses back.

**Observable rule.** Set sign(SMA50−SMA200) on completed daily closes, changing exposure on a cross. IN-001. Use tradable total-return adjustments where appropriate.

**Management.** Reverse on opposite cross. Count reversal as closing and reopening, report financing across both legs.

**Market, implementation and failure.** Liquid stocks, indices, FX and futures; daily to weekly. Easy automation. Low turnover in trends, costly whipsaws in sideways markets. Mechanical market beta can explain gains.

**Evidence and falsification.** L2 S08–09 and S12–13 are broader trend and technical-rule evidence. E0 for 50/200. Compare to lagged historical-mean direction and equal-risk passive exposure.

<a id="st-002"></a>

### ST-002 · Channel breakout / Donchian trend

**Idea and practitioner use.** Repeated extremes may indicate demand that takes time to clear. Practitioners enter strength and trail a shorter channel.

**Observable rule.** Long on first completed close above highest high of prior 20 bars, short below prior 20-bar low. IN-007. Size at next available side.

**Management.** Exit long below prior 10-bar low, mirror short. Gap exits execute at available price. Distinguish continuous stops from close signals.

**Market, implementation and failure.** OHLC plus executable quotes; swing futures, equity indices or liquid stocks. Automatable. Trend regime favorable; range crossings pay repeated spreads. Futures roll can counterfeit a break.

**Evidence and falsification.** L2 S12–13 mixed and family-level. Test incremental net payoff against exposure-matched trend and permuted extreme dates. Counts 20/10 as a convention.

<a id="st-003"></a>

### ST-003 · Trend pullback / buy the dip

**Idea and practitioner use.** A temporary inventory move may interrupt larger drift. Practitioners seek cheaper entry during a trend.

**Observable rule.** Example long only: SMA50 rising over five closes, prior close below EMA10, latest close above it. Buy next ask, one position. IN-001/002.

**Management.** Exit at fifth completed bar or when close breaks last confirmed pullback low. Freeze priority and stop mechanics.

**Market, implementation and failure.** Stocks, metals or index futures; hours to days. OHLC and quotes. Automatable. Strong drift favors long beta; fresh news can permanently reset value. More turnover than continuous trend.

**Evidence and falsification.** E0; L2 S08 concerns own-return momentum, no direct support for dip entry. Compare buying matched trend days without pullback at equal exposure and costs.

<a id="st-004"></a>

### ST-004 · Opening range breakout / initial balance break

**Idea and practitioner use.** Opening price discovery can reveal persistent imbalances. Traders wait for a defined cash opening range to finish.

**Observable rule.** Compute high/low first 30 regular-session minutes, trade first later close outside, one entry per session. An initial-balance hour is another convention. Exclude half-days or specify them ex ante.

**Management.** Fixed session close minus an execution buffer, or one range-width protective stop; freeze one primary exit.

**Market, implementation and failure.** Intraday equities, ETFs and index futures with a meaningful cash auction. Need exchange calendar, auctions, trades and quotes. Automatable. Thin open, gap and price limits change fills; arbitrary midnight in crypto changes event meaning.

**Evidence and falsification.** E0 for this exact rule. ORB publication Q01 uses a different construction; publication alone is insufficient. Compare matched clock/random direction and alternative non-opening range fixed beforehand.

<a id="st-005"></a>

### ST-005 · Bollinger squeeze / volatility contraction breakout

**Idea and practitioner use.** Quiet trading may precede a catalyst or persist. Traders wait for both contraction and directional confirmation.

**Observable rule.** Width IN-018 below prior 120-bar 10th percentile, then a close beyond prior upper/lower band within five bars. One signal per contraction.

**Management.** Exit after ten bars or opposite channel cross under a fixed rule. A stop order can jump through its trigger.

**Market, implementation and failure.** Intraday to daily liquid assets. OHLC and quotes. Automatable. Squeezes can simply persist, especially in overnight periods; news slippage may dominate.

**Evidence and falsification.** [D03](../sources.md#d03) documents bands; L2 S14 supports risk persistence only. E0. Test future unsigned variance versus same-clock baseline first; test signed net return separately against matched breakout without squeeze.

<a id="st-006"></a>

### ST-006 · Range fade / Bollinger re-entry

**Idea and practitioner use.** Inventory absorption can draw price toward a local mean in a stable range. Traders fade excursions.

**Observable rule.** Close below prior lower band, subsequent close back inside within three bars; next executable buy. Mirror upper band. IN-018; freeze center/window.

**Management.** Exit at first close across center or after ten bars. Invalidation beyond initial low/high based on preselected stop policy.

**Market, implementation and failure.** Liquid range-bound intraday or swing markets, OHLC plus bid/ask. Automatable. Structural repricing and repeated spread crossing are central failure modes.

**Evidence and falsification.** E0. [D03](../sources.md#d03) explicitly discourages treating a band touch as a standalone trade. Compare to random entries matching volatility/session; test range stability using prior observations only.

**Chan Study 002.** Bollinger thresholds can make a re-entry rule more selective than continuous z-score sizing, but bands, exits and scaling are choices; adding into an adverse move increases break risk. Use quotes available after the threshold and do not infer a fill at the signal print. [D34](../sources.md#d34), chs. 2-3, printed pp. 46-48, 70-83. Historical examples remain E0 for GoldEdge efficacy.

<a id="st-007"></a>

### ST-007 · Horizontal support / resistance rejection

**Idea and practitioner use.** Published levels may coordinate attention or orders. Practitioners trade a failed attempt to pass a known level.

**Observable rule.** Use yesterday's published level or previous session low available before touch. First approach from above, touch within one tick and close above. Define tolerance and bid/trade convention. Mirror resistance.

**Management.** Exit at fixed horizon or close through level. One trade per level; repeated touches are dependent.

**Market, implementation and failure.** Intraday FX, indices, stocks. Quotes plus timestamped level sources. Automated with fixed levels; discretionary drawn lines require annotation. Costs high if anticipated distance is small.

**Evidence and falsification.** S02 found FX interruptions at some contemporaneously published levels. Intraday interruption is a different endpoint from net profit. Compare to price-distance- and round-number-matched sham levels.

<a id="st-008"></a>

### ST-008 · Candlestick engulfing / two-bar reversal

**Idea and practitioner use.** Traders interpret reversal of a prior candle's real body as a shift in pressure after a decline.

**Observable rule.** Prior C<O, current C>O, current O≤prior C and current C≥prior O, at least one strict boundary, after a negative five-bar return. Enter next available buy. Mirror bearish.

**Management.** Exit after three bars or at prespecified invalidation. No use of signal bar close as a fill.

**Market, implementation and failure.** Daily listed stocks, futures or intraday charts. Automated from clean OHLC and quotes. Session gaps, bid/ask bounce and arbitrary bar cuts matter. Fail in persistent trends.

**Evidence and falsification.** S03 is directly unfavorable for a family of candles in DJIA stocks. S01 concerns different patterns. E0 exact rule. Compare conditional returns to a matched prior decline and same-sized current reversal.

<a id="st-009"></a>

### ST-009 · Hammer / pin bar / wick rejection

**Idea and practitioner use.** Long lower wick is often read as rejection. OHLC only reveals extremes and endpoints.

**Observable rule.** Body=abs(C−O); lower=min(O,C)−L, upper=H−max(O,C). Require body≥one tick, lower≥2×body, upper≤body, prior five-bar return negative. Buy following bar.

**Management.** Exit at next third close signal or protective stop below low with gap handling. Freeze one primary horizon.

**Market, implementation and failure.** Daily stocks or sessioned futures, or intraday with tick-level spread checks. Automatable. A single bad tick or spread spike can create a hammer; direction of intrabar sequence unknown.

**Evidence and falsification.** S03 family-level negative; E0 for this precise definition. Compare to same-range bars with same prior trend and closing location.

<a id="st-010"></a>

### ST-010 · Head and shoulders / neckline break

**Idea and practitioner use.** Progressively weaker attempts to exceed a high may accompany fading demand. Chartists sell a confirmed neckline break.

**Observable rule.** Identify five alternating pivots high-low-high-low-high with k=3 bars each side. Middle high largest, shoulders within one prior ATR. At confirmation of fifth pivot project line through two lows; first subsequent close below enters short.

**Management.** Exit after predetermined ten bars or close above right shoulder. Pivots become tradable k bars after extreme.

**Market, implementation and failure.** Daily stocks, ETFs, FX. Requires OHLC, quote-side shorts and borrow. Automatable with frozen pivot/tolerance, many discretionary definitions. Sideways series generate attractive shapes by chance.

**Evidence and falsification.** S01 nonparametric recognition tested distributions; no independent net result for this proxy. Compare similar five-pivot patterns under shuffled shoulder ordering, matching break state and scale.

<a id="st-011"></a>

### ST-011 · Fibonacci retracement / extension target

**Idea and practitioner use.** Some traders attribute coordination to common fractions. Mathematical ratios supply geometry; whether orders cluster there is empirical.

**Observable rule.** In an up-leg between confirmed pivots A,B, record first subsequent touch of B−.618(B−A) and a close back above it. Enter next ask. Define pivot delay and cancel if touch predates confirmation. IN-024.

**Management.** Stop on executable break below A, target B or projection C+1.618(B−A) only if C already observable. Choose one before testing.

**Market, implementation and failure.** Any directional series, hours to weeks. Automatable with causal pivots. Anchor churn and multiple nearby fractions generate many trials. Repricing can invalidate leg.

**Evidence and falsification.** [D04](../sources.md#d04) vocabulary only. E0. Test equal-width zones at equally spaced non-Fibonacci fractions matched on distance and touch frequency. Include every fraction and anchor tried in family.

<a id="st-012"></a>

### ST-012 · Inside bar / range compression continuation

**Idea and practitioner use.** Smaller range inside a prior bar may represent temporary balance. Practitioners enter expansion beyond the mother bar.

**Observable rule.** Latest H<prior H and L>prior L. Store mother high/low; first executable break within three bars sets direction. At most one entry. IN-007/017.

**Management.** Exit at a fixed horizon or opposite mother boundary. If both endpoints crossed in one OHLC bar, tick replay or indeterminate event required.

**Market, implementation and failure.** Intraday/daily stocks, futures, crypto. Automatable with event ordering and executable sides. Gaps and repeated tiny ranges inflate friction. News can reverse a valid break.

**Evidence and falsification.** E0. S03 and L2 S12–13 bound general chart-rule claims. Compare to a prior range of identical width and volatility without the containment condition.
