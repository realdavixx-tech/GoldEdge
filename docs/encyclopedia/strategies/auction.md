# Auction, liquidity and discretionary chart language

[Catalog conventions](README.md) govern availability, entry timing, sizing, exits and evidence. Each rule below is one reproducible example of a family. Controls and empirical boundaries are part of the entry.

<a id="st-013"></a>

### ST-013 · ICT fair value gap / FVG retrace

**Idea and practitioner use.** Practitioners label a three-bar non-overlap during displacement and watch for a revisit. The middle bar may have traded throughout the entire interval.

**Observable rule.** Bullish proxy: after bar t closes, Lₜ>Hₜ₋₂. Store [Hₜ₋₂,Lₜ]. On first later visit, buy after a close back above midpoint, before a close below zone. Define exact bid/trade semantics.

**Management.** Exit at prior impulse high or after ten bars; expire untouched zones after a fixed horizon. Freeze first-touch and overlapping-zone priority.

**Market, implementation and failure.** OHLC across liquid instruments, minutes to days. Mechanical proxy automatable. True exchange gaps, missing quotes and arbitrary session bars have different causes. Entry slippage high in impulse markets.

**Evidence and falsification.** [D09](../sources.md#d09), post-2021 vocabulary only. No screened direct net evidence. Distinguish gap revisit probability from profit of entry. Compare with impulse-size/width-matched control zones at the same distance.

<a id="st-014"></a>

### ST-014 · Order block / last opposing candle retest

**Idea and practitioner use.** Practitioners mark the last opposing candle before displacement as a possible supply/demand zone. Institutional ownership cannot be inferred from that candle.

**Observable rule.** Example bullish proxy: close exceeds prior 20-bar high by .5 prior ATR; pick most recent down candle in previous five completed bars. Store its high and low at breakout time. Trade first later touch and close above zone high.

**Management.** Invalidate below zone low, exit on clock. When multiple zones qualify take newest; expire after fixed number of bars.

**Market, implementation and failure.** FX, stocks, futures or crypto OHLC plus quotes. Automatable proxy; discretionary labels vary by body versus wick. Quiet price gaps and wide spreads mimic displacement.

**Evidence and falsification.** [D10](../sources.md#d10) terminology; L2 S06–07 require observed flow, giving no direct evidence for the candle rule. Compare to random prior candles with matched width, direction, age and distance. E0.

<a id="st-015"></a>

### ST-015 · Liquidity sweep / stop run / Wyckoff spring or upthrust

**Idea and practitioner use.** A breach followed by return through a level can reflect exhaustion, triggered stops or ordinary noise. Wyckoff and ICT use related visual events in different frameworks.

**Observable rule.** For a bullish proxy, trade below previous session low by ≥one tick then close back above on same completed bar. Enter next ask. Define the session before looking; one sweep per side.

**Management.** Exit at predetermined time or close beyond sweep extreme. News can skip the stop.

**Market, implementation and failure.** Intraday on sessioned FX, indices, futures. Automatable observable pattern. Without actual stop-order data cannot infer intent or the amount swept. Costly at opens.

**Evidence and falsification.** [D09](../sources.md#d09)/[D10](../sources.md#d10) vocabulary, S02 only adjacent level evidence. Compare to matched near-misses and ordinary failed breaks. Test net trade separately from reversal frequency. E0.

<a id="st-016"></a>

### ST-016 · Break of structure / change of character / market structure shift

**Idea and practitioner use.** Trend traders describe ordered swing highs and lows; ICT uses related terminology for a change in direction. Definitions vary across educators.

**Observable rule.** After sequence of two lower confirmed highs and lows, mark newest confirmed high. First close above that high enters long. With 3-left/3-right pivots confirmation is three bars late.

**Management.** Exit on fresh confirmed lower break or fixed time. Store the time the classifier changed, not the historical extremum timestamp.

**Market, implementation and failure.** OHLC, any liquid market; intraday/swing. Automatable given tie and pivot rules. Fails in chop; zigzags drawn with future bars repaint. Bid/ask spread may be wider than swing.

**Evidence and falsification.** [D09](../sources.md#d09) vocabulary only; S01 relevant to objective shape detection. Compare to simpler n-bar breakout with same direction, volatility and turnover. E0.

<a id="st-017"></a>

### ST-017 · Developing VWAP reversion / anchored VWAP reclaim

**Idea and practitioner use.** An average traded price gives a visible reference. Traders fade excursions in balance or follow a reclaim after a defined event.

**Observable rule.** Example reclaim: fix anchor at a publicly known earnings reopening, compute cumulative trade VWAP. After five completed minutes below it, buy following first close above. No search over past swing anchors. IN-025.

**Management.** Exit on next close below VWAP or after 30 minutes. Benchmark a same-clock trend cross; keep reversion as a different sign/family.

**Market, implementation and failure.** Listed equities/futures with actual trade size; anchored swing implementations possible. Automatable. Mark of volume at fragmented venues and late block prints can dominate. Repeated crosses expensive.

**Evidence and falsification.** [D05](../sources.md#d05) defines benchmark. E0 for directional use. Compare to a time-weighted average with identical anchor and price-only recovery. Ask whether volume weighting adds net information.

<a id="st-018"></a>

### ST-018 · Prior value-area rejection / auction rotation

**Idea and practitioner use.** Auction practitioners expect rotation back toward accepted prices in balanced sessions, and continued exploration when prices are accepted outside value.

**Observable rule.** Use *previous* complete session volume profile, fixed one-tick bins, fixed 70% algorithm. First open outside upper VA followed by two completed closes inside enters short. Reverse lower case. IN-029/030.

**Management.** Prior POC target or fixed session cutoff. Freeze definition of acceptance and distance. Developing and prior profiles are different variants.

**Market, implementation and failure.** Intraday exchange futures, liquid stocks. Needs trades by price and session conventions. Automatable. A strong repricing session leaves old value behind; apparent profile can change with vendor binning.

**Evidence and falsification.** [D06](../sources.md#d06)/[D07](../sources.md#d07) practitioner rationale only. Compare to range-percentile levels of equal width ignoring volume, same clock. A prior area containing 70% of mass says nothing about today's probability. E0.

<a id="st-019"></a>

### ST-019 · Footprint absorption / delta divergence

**Idea and practitioner use.** Large aggressive volume with little price progress may indicate replenishing passive liquidity. A footprint cannot identify a participant or distinguish multiple incoming limit orders.

**Observable rule.** At predeclared level, require aggressive sell volume above lagged same-clock 90th percentile and downside progress ≤one tick in a fixed 10-second window. Buy only after a later uptick and actual order latency. IN-031/033.

**Management.** Exit at fixed seconds/minutes or when level breaks. Include adverse selection and missed entries. Compare information horizon against achievable latency.

**Market, implementation and failure.** Centralized futures/equities or single crypto venue with trade flags and synchronized quotes. Automatable proxy; OTC tick volume insufficient. Absorber may disappear. Very high cost sensitivity.

**Evidence and falsification.** [D08](../sources.md#d08) measures prints; L2 S07 explains contemporaneous impact. No direct future net evidence. Match intensity/spread/news and compare to unclassified volume. E0.

<a id="st-020"></a>

### ST-020 · Passive spread capture / two-sided market making

**Idea and practitioner use.** Liquidity suppliers can earn spread as compensation for stale quotes, inventory risk and informed flow. This is an inventory strategy, not chart scalping.

**Observable rule.** Example post bid and ask one tick from reference mid when spread ≥2 ticks. Skew reservation mid downward by κ×inventory for positive inventory, cancel on stale feed, cap filled inventory.

**Management.** Replace quotes after fresh book updates, reduce exposure at limit, force marked liquidation at session end. Count hedge and reject costs.

**Market, implementation and failure.** High-frequency lit order books. Requires queue model, matching rules, fees/rebates, cancellation latency, full order state. Automatable in principle. Losing queue position, toxic flow and jumps can exceed spread earned.

**Evidence and falsification.** L2 T01/S07 theoretical foundation and explanatory evidence; no GoldEdge market-making result. Test realized spread after adverse markout and end inventory versus fixed symmetric quotes. Touches alone cannot fill orders.
