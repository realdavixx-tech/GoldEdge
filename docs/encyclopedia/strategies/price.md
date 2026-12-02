# Price, trend and range strategies

[Catalog conventions](README.md) govern availability, entry timing, sizing, exits and evidence. Each rule below is one reproducible example of a family. Controls and empirical boundaries are part of the entry.

<a id="st-001"></a>

### ST-001 · Moving-average crossover / dual MA trend

**Idea and practitioner use.** Underreaction or persistent hedging may sustain moves. Traders hold the prevailing direction until the fast average crosses back.

**Observable rule.** Set sign(SMA50−SMA200) on completed daily closes, changing exposure on a cross. IN-001. Use tradable total-return adjustments where appropriate.

**Management.** Reverse on opposite cross. Count reversal as closing and reopening, report financing across both legs.

**Market, implementation and failure.** Liquid stocks, indices, FX and futures; daily to weekly. Easy automation. Low turnover in trends, costly whipsaws in sideways markets. Mechanical market beta can explain gains.

**Evidence and falsification.** L2 S08–09 and S12–13 are broader trend and technical-rule evidence. Kaufman compares moving averages and related trend rules in a source-reported historical Eurodollar sample (D45, Ch. 8, pp. 307–309); E0 for this 50/200 rule. Compare to lagged historical-mean direction and equal-risk passive exposure.

<a id="st-002"></a>

### ST-002 · Channel breakout / Donchian trend

**Idea and practitioner use.** Repeated extremes may indicate demand that takes time to clear. Practitioners enter strength and trail a shorter channel.

**Observable rule.** Long on first completed close above highest high of prior 20 bars, short below prior 20-bar low. IN-007. Size at next available side.

**Kaufman/Wilder swing alternative.** This is a separate event rule, not a Donchian channel. Kaufman's Swing Index combines close-to-close direction with current/prior open-to-close movement and volatility scaling; daily SI values are cumulated into ASI. A swing high/low is an ASI local extreme requiring the following day's ASI for confirmation. Enter long when ASI crosses a prior confirmed high swing point, short when it crosses a prior confirmed low. A long SAR begins at the recent low swing point and can trail to the lowest price low between the latest ASI high and the close where ASI has fallen 60 points; mirror for shorts. The “60” threshold is the source rule, not a GoldEdge setting (D45, Ch. 5, p. 165). The exact SI coefficient formula is not restated here because the scanned equation was not fully reconciled.

**Donchian management.** Exit long below prior 10-bar low, mirror short. Gap exits execute at available price. Distinguish continuous stops from close signals.

For a swing-index implementation, delay swing-point eligibility until the next observation confirms it, and treat SAR as a trigger requiring a later executable quote. An unconfirmed peak plotted retrospectively is look-ahead.

**Market, implementation and failure.** OHLC plus executable quotes; swing futures, equity indices or liquid stocks. Automatable. Trend regime favorable; range crossings pay repeated spreads. Futures roll can counterfeit a break.

**Evidence and falsification.** L2 S12–13 mixed and family-level. Kaufman documents an N-day breakout construction and source-reported trend comparisons (D45, Chs. 5 and 8, pp. 200, 307–309). Test incremental net payoff against exposure-matched trend and permuted extreme dates. Counts 20/10 as a convention.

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

**Evidence and falsification.** E0. [D03](../sources.md#d03) explicitly discourages treating a band touch as a standalone trade. Kaufman presents oscillator thresholds as timing aids rather than proof of a stand-alone reversal edge (D45, Ch. 9, pp. 360, 401). Compare to random entries matching volatility/session; test range stability using prior observations only.

**Chan Study 002.** Bollinger thresholds can make a re-entry rule more selective than continuous z-score sizing, but bands, exits and scaling are choices; adding into an adverse move increases break risk. Use quotes available after the threshold and do not infer a fill at the signal print. [D34](../sources.md#d34), chs. 2-3, printed pp. 46-48, 70-83. Historical examples remain E0 for GoldEdge efficacy.

<a id="st-007"></a>

### ST-007 · Horizontal support / resistance rejection

**Idea and practitioner use.** Published levels may coordinate attention or orders. Practitioners trade a failed attempt to pass a known level.

**Observable rule.** Use yesterday's published level or previous session low available before touch. First approach from above, touch within one tick and close above. Define tolerance and bid/trade convention. Mirror resistance.

**Management.** Exit at fixed horizon or close through level. One trade per level; repeated touches are dependent.

**Market, implementation and failure.** Intraday FX, indices, stocks. Quotes plus timestamped level sources. Automated with fixed levels; discretionary drawn lines require annotation. Costs high if anticipated distance is small.

**Evidence and falsification.** S02 found FX interruptions at some contemporaneously published levels. Intraday interruption is a different endpoint from net profit. Kaufman discusses trader attention around round-number/chart references but does not prove a fillable CFD profit (D45, Ch. 4, pp. 142, 147). Compare to price-distance- and round-number-matched sham levels.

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

<a id="st-043"></a>

### ST-043 · One-day shock reversal / opening-gap fade

**Mechanism and source example.** A sharp one-day move or opening gap may include temporary inventory pressure, order imbalance or an overreaction that partially reverses. Kaufman separately discusses close-to-close shocks and opening gaps; their inputs must not be conflated. The book reports a 30-stock Dow example over Dec. 1995–Feb. 1999, with selected 4–5% gap thresholds and short holds; fewer than half of individual stocks were net profitable even though the aggregate was described favorably (D45, Ch. 15, p. 671).

**Observable family.** Let prior close be `Cₜ₋₁`, current open `Oₜ` and current close `Cₜ`. Opening gap `gₜ=Oₜ/Cₜ₋₁−1` and close return `rₜ=Cₜ/Cₜ₋₁−1` are different events. A generic reversal family takes the opposite sign after a predeclared large `g` or `r`, then measures a fixed short horizon from the first eligible executable quote. The threshold, event definition, entry time and exit horizon are separate degrees of freedom; this card does not fix them for a GoldEdge experiment.

**Market, execution and failure.** Most directly interpretable in sessioned cash equities with a meaningful previous close and opening auction. A CFD reopen can instead inherit a futures or broker quote jump. Wide opening spreads, one-sided price discovery, scheduled news and persistent repricing can exceed a small expected retracement. Daily stock results do not establish behavior over 15-minute to six-hour XAUUSD, EURUSD, US100 or US500 holds.

**Evidence and limits.** E0 for a net trade. The cited result is Kaufman's historical summary, not an independent replication, family-adjusted test or modern CFD execution study. It is not evidence that all gaps fade, and it is not a selected GoldEdge candidate. Preserve the positive aggregate and the losing-stock dispersion together.

<a id="st-044"></a>

### ST-044 · Adaptive, volatility-normalized intraday breakout

**Mechanism and source example.** The system attempts to distinguish an unusually large range extension from normal movement at the selected horizon, while using a path-efficiency state to vary responsiveness. A true expansion may reflect information or inventory clearing; normalization only makes the scale state-dependent and does not establish direction predictability.

**Observable family.** After a completed `n`-bar window, compare its high/low extension with a scale built from `n^a` and `ATR(n)`; enter when the normalized extension crosses separately defined upper or lower thresholds, and flatten before the stated session end. Kaufman's example searches at least `n`, exponent `a`, upper threshold and lower threshold (D45, Ch. 17, pp. 748–749). The source code/example is not being reproduced as a turnkey system; its exact bar clock, threshold convention, seed and fill rules need independent reconciliation before any use.

**Market, execution and failure.** The book illustrates one Nasdaq-100 ETF/intraday setting. A CFD quote series can provide OHLC and bid/ask for a separately specified bar, but spread expansion and gaps through stops matter most at the threshold. Session, venue, daylight-saving and bar-finalization rules affect the signal. Adaptation can react quickly after a jump, then reverse; it cannot know whether the jump is noise or a lasting repricing.

**Evidence and limits.** E0. This is a source-reported optimized example with four or more selected design choices, one historical instrument setting and no independent replication in GoldEdge. Thresholds, cost treatment and holdout independence limit interpretation. KAMA/ER is an adaptive state input, not a stand-alone edge. Do not rank this method as a future research candidate from its appearance in the book.

## Study 010 implementation links

Carver’s [range-location breakout](../study-010-strategy-cards.md#ge-s010-21) extends ST-002 with a graded forecast before a range extreme. [Normalised trend](../study-010-strategy-cards.md#ge-s010-17) adjusts increments before crossover. [Acceleration](../study-010-strategy-cards.md#ge-s010-23) differences the scaled trend. They share continuation as an economic family. [Fast mean reversion and the trend-compatible version](../study-010-strategy-cards.md#ge-s010-26) extend ST-006/043 with a daily anchor, an hourly trade clock and explicit order levels. The original passive fill assumptions require separate evidence on CFDs.
