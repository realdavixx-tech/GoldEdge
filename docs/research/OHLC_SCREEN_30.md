# OHLC Screen 30

[Machine-readable budget](../../experiments/ohlc-screen-30.json) · [Executable Python signal reference](../../goldedge/ohlc_signals.py)

**Original frozen design: 30 discovery configurations.** See the completed exploratory outcome at the end of this document. The design below is preserved as the original specification. Twelve XAUUSD, fourteen US100 and four EURUSD. The budget counts each specified instrument, timeframe, direction policy and parameter vector once. Both directions are rules within a row. Base and stress are mandatory cost scenarios on the same row. The 11 templates share economic exposures and should not be treated as independent discoveries. No Cartesian expansion, direction selection, parameter refit or filter search belongs to this budget.

| Trials | Signal | Main failure case |
|---|---|---|
| 01–03 | ATR-scaled EMA slope crosses a positive threshold | Whipsaw and passive drift |
| 04–06 | Rolling multiday channel break with ATR buffer | False breakout, especially under liquidation pressure |
| 07–09 | Rising dual-average trend with a pullback and reclaim | The pullback is the start of a reversal |
| 10–12 | Penetrate and reject a rolling extreme in a low-efficiency regime | Real price discovery through the level |
| 13–15 | Re-enter an outer Bollinger band when the center is flat | Reversion to the center cannot pay the spread |
| 16–18 | Low short/long true-range ratio followed by an expansion break | Compression predicts variance without signed follow-through |
| 19–20 | Inside bar clears its parent in the direction of EMA trend | Brief break on sparse prints |
| 21–23 | Trend-aligned ATR impulse closes near its favorable extreme | Entry arrives after the imbalance is complete |
| 24–25 | US100 cash-open gap retraces a minimum fraction toward prior close | A durable overnight revaluation keeps running |
| 26–27 | Momentum crosses a threshold in a pre-existing high-volatility regime | Stacked spread, gaps and clustered losses |
| 28–30 | Two-return RSI rebounds above oversold in an established bull trend | Long equity or gold exposure explains the payoff |

The [encyclopedia and Studies 001–012](../encyclopedia/ASTRA_DISCOVERY_HANDOFF.md#complete-knowledge-base) inform the designs. Harris and Kissell motivate crossing costs and gap treatment. Chan and Carver supply reversion, trend and trade-off comparisons. Kaufman supplies range and efficiency measurements. Ilmanen motivates competing risk and behavioral explanations. Aronson, Pardo and López de Prado govern search accounting and causality. Laïdi and Study 012 motivate exact clocks and instrument-level attribution. The [negative evidence ledger](RETAIL_EXPLORATORY_RESULTS.md) remains binding context. The manifest excludes the closed gold endpoint and opening-range strategies, discontinued quote withdrawal, exploratory gold 16/64 EMA direction and US100 closing demand, as well as the original blocked timing designs. These rows ask other questions and retain the prior results.

## Input and eligibility

- **Manifest.** Each row binds exactly one template, parameter map, instrument, timeframe, sides, stop multiplier, target, time limit and fixed risk. Instrument and profile objects resolve the data feed, clock, account and scenario costs. There are no external predictors, tick features, volume fields or fitted statistics.
- **Bars.** Use venue-observed midpoint OHLC with UTC open/close timestamps on the dated session grid, partition and provenance hashes, and an explicit open/missing/closed schedule. Build from authorized discovery sources or use demonstrably equivalent midpoint bars. Anchor M5 through H1 to local session start. Use complete scheduled bars wholly within the window. Gold D1 bars run from the preceding scheduled weekday 10:30 New York boundary to the current one and include only provider-open segments. Include scheduled weekend price jumps in D1 true range. Require the precise dated calendar for each source and FTMO contract.
- **Rolling history.** Feed bars in order across scheduled session breaks. Insert a null OHLC row for every missing scheduled bar and exclude scheduled closures from the row index. Reindex before evaluating expressions. Never forward fill. Computed statistics require consecutive available values on that grid. An EMA reseeds after a missing input. Preserve no-trade and incomplete sessions. Readiness is evaluated as inputs arrive. A later data gap never removes a previously accepted trade.
- **Session anchors.** `session_bar` counts from 1 at each opening, including scheduled missing bars. Only trials 24–25 require `session_open` (current 09:30 midpoint open) and `prior_close` (preceding regular session's last midpoint before 16:00). The latter needs an extra dated anchor outside the 15:30 strategy cut. Both sessions must be full regular sessions with comparable CFD price basis. An unresolved cash or dividend adjustment blocks that gap signal. Apply cash events to other positions if exposed to them.
- **Readiness.** The gold New York slices have bounded precedent. Exact bar paths, expanded starts and D1 coverage still need checking. US100's cash-close audit does not qualify 09:30–15:30 bars. Validate that window and any extra anchors independently. The four EURUSD designs limit requirements to a single instrument between 07:00 and 09:30 London, inside the existing staging window. Test continuity and exit proxies before any EURUSD performance run. Retain all four if data qualification is pending and record the block. D1 requires full holding-period data, broker financing and account reset treatment for any later commercial test. [Discovery archive qualification](DISCOVERY_DATA_QUALIFICATION.md) · [Retail qualification](RETAIL_DISCOVERY_QUALIFICATION.md)

## Expression contract

The arrays are prefix expressions. The `features` array lists ordered name-expression pairs. A quoted name refers to an input or a previously defined feature. `$name` binds the row's numeric parameter. A numeric constant is available on every row. At each completed bar evaluate long with the raw series. For short negate O, C, session open and prior close, and replace H and L with −L and −H. TR, ATR and session index keep their original values. An entry true in both directions produces no order. The three RSI rows are long-only.

| Operator | Definition at bar `t` |
|---|---|
| `add sub mul div abs gt ge lt le all` | Ordinary arithmetic, comparisons and conjunction. Zero denominator is undefined. Conjunction is false if any operand is false, undefined if any remaining operand is undefined. Other operators propagate undefined inputs. |
| `lag(x,n)` | Value of x at t−n |
| `sma std min max(x,n)` | Mean, population standard deviation, minimum or maximum of the n observations ending at t, inclusive |
| `ema(x,n)` | Seed with the first n-value mean, then previous EMA plus `2/(n+1)` times the difference between the current value and previous EMA |
| `er(x,n)` | Absolute net change divided by sum of absolute changes over n differences. Zero movement gives 0. |
| `rsi(x,n)` | 100 times sum of positive changes divided by sum of absolute changes over n differences. Zero movement gives 50. |
| `TR`, `a` | TR is max(H−L, abs(H−previous C), abs(L−previous C)). Use H−L on the first intraday bar and undefined if the preceding scheduled input is missing anywhere else. `a` is SMA(TR,14). |

`load_trials()` returns the ordered resolved rows. Pass one row and a list of OHLC dictionaries with `O,H,L,C,session_bar` plus required anchors to `evaluate_trial()`. It returns entry side (1, −1, 0, or null if unavailable), stop distance, and exit flags for each completed bar. Time alignment, calls to the portfolio simulator and logs belong to the batch adapter. The reference code reads only the specification and its argument, with no archive loader or fill simulator.

## Screen execution

1. **Entry.** Queue a market order for the next scheduled bar open after the completed signal. An intraday fill must be at least 15 minutes after the session start and strictly before the last scheduled bar's open. No overnight intraday entries. One fill per session per row. D1 permits one position. Ignore entries while holding, and do not reverse on an exit bar. Expire an order if its single intended entry bar is unavailable. At the final discovery boundary force liquidation at the last scheduled bar open strictly inside the partition and suppress new entries there. Keep any missing liquidation unresolved.
2. **Brackets and exit.** Freeze `D = stop_atr × a` at the signal. From the modeled entry fill set the stop D away and target `target_r × D` favorable. Null target leaves profit uncapped. Round both levels away from entry to the tick grid. On each bar first test a carried bracket against the opening liquidation side. An adverse gap stops at that side, with additional adverse slippage. A favorable gap fills at the target cap subject to adverse slippage. Then execute any pending timed or signal exit at the opening side before testing the interior. An executed entry gets its bracket on that bar. A long tests bid lows and highs, a short tests ask highs and lows. If the interior touches both levels, use stop first and log ambiguity. Stop/target touches use the trigger price with adverse slippage and rounding. An exit expression true at a completed bar queues a market exit at the next open. An undefined exit expression creates no instruction. Exit at the open of bar i + `max_hold_bars` after entry at i, or at the last scheduled intraday bar's open if earlier. If an exit bar is missing, persist the exit request to the first later available opening side and log the missed deadline and unknown exposure. While anything is unresolved, admit no new trade for that row.
3. **Costs and position size.** Each scenario turns midpoint OHLC into bid and ask by subtracting or adding half its full spread. Enter or exit on the appropriate side, add the adverse per-side slippage, round buys up and sells down, then book the per-lot fee for that fill. Spread comes through prices once. Hold the signal and size calculation constant across cost scenarios. With stress spread (s), slippage (j), one-side commission (f), price-unit USD value (V) per lot and tick (delta), abstain unless (D ≥ 4(s+2j+2f/V+2delta)). Lots are the greatest allowed increment with stress loss budget per lot (V(D+gD+j+2delta)+2f+mathrm{carry reserve}) within `initial_usd × risk_bp / 10,000`, where (g) is the gap reserve from the manifest. Use five stress calendar nights of carry reserve for D1, zero for intraday. Reject below minimum lot. D1 debits the scenario's adverse carry each Prague midnight when open, including calendar weekends. The proxy tariff is deliberately simple. Dated financing and booking rules, volume tiers and measured fills are later inputs. Entry/exit round-trip debit and gap risk are separate. Compare actual margin before any broker-facing execution.
4. **News and risk.** Apply the reference Standard profile's affected-event calendar as known at decision time, with a five-minute buffer on each side as a screening assumption. When that calendar is available, veto an entry if its planned exposure through the earlier time/session exit intersects a blocked interval. Stops and targets can execute during such a window, so they do not justify entry. Use dated venue breaks. If the historical news calendar is unavailable, label the OHLC scenario as news-unverified and preserve that limitation. Report bar-level marked drawdown as a proxy. Stop-first and price-side estimates do not establish true fill chronology, liquidation equity at Prague reset, Challenge pass probability or payout survival. [FTMO news mechanics](https://ftmo.com/faq/can-i-trade-news/) · [FTMO objectives](https://ftmo.com/en/trading-objectives/)

## Trial record

The checked-in ledger is the manifest's 30 IDs with initial status `unrun`. For an authorized run store one record per declared ID, including no-signal, blocked and failed runs, with the identities and result fields in `future_log`. Bind the resolved SHA-256, full manifest, code, inputs, calendar and coverage before performance access. Publish aggregate decisions and provenance and keep private bar inputs and trade ledgers local. Report both cost scenarios and unresolved exposures. Keep flat and same-clock matched-risk long as controls. For the latter use candidate entry times, candidate lot counts and candidate realized exit times with its own quote sides. This paired diagnostic conditions on candidate holding time. Neither control can become a candidate from this budget.

Raw screening is limited to 2015–2021. Rank only as exploratory evidence and retain the complete trial log including overlapping prior designs. The [frozen protocol](../RESEARCH.md) governs any later preregistered comparison and multiplicity, chronological walk-forward, lockbox and prospective testing. The design has no market run, experiment registration, outcome or account authorization.


## Completed exploratory screen — 2026-12-03

Operator-reported outcome of `OHLC-SCREEN-30-INTRADAY-001`, on 2015–2021 discovery data, retained in `local/ohlc-screen-30-manual-001/`. The operator's read-only script verified the report's completed result and SHA-256 against the central registry and verified the leaderboard hash against the report; the operator subsequently supplied the exact attempt ID and hashes below. No independent remote access to the private artifacts is claimed.

| Provenance field | Recorded identity |
|---|---|
| Attempt | `a08b4d0b-3af5-47a0-96c5-6ad0f7070607` |
| Report SHA-256 | `0264a9d1b80d58a2699736e0c33ea56d190bec4f4eb0799a8338c31d054c84f5` |
| Leaderboard SHA-256 | `27b4b89efe273d2336dcef1a23ac69d10f02ac0e35d48f32c4d5c0d8bb075832` |
| Input SHA-256 (as recorded in report) | `b7f2756d5800e611fc48108cfc3b8491e84bb7713c8972454dcfa72a29e6dec5` |
| Code SHA-256 (as recorded in binding) | `1f36c41a86415d619a571373639b0500da240d2935308404513393d0200a33b4` |
| Manifest SHA-256 (as recorded in binding) | `2578129f56fb39b12cf9f1aec2ad108e2b94ba915e61ec29420e8f90d9175cc5` |

The input, code and manifest identities are transcribed from the report, not independently recomputed during this reset.

| Status | Count |
|---|---:|
| Completed | 25 |
| Coverage-blocked | 5 |
| Shortlisted | 0 |
| Positive base modeled net (of completed) | 5 |
| Positive stress modeled net (of completed) | 1 |
| Flat in both | 1 |

Only OHLC30-27 (US100 M30 high-volatility momentum) had positive stress net (+78.50 USD; base +199.76 USD), but it did not satisfy the full preregistered advancement gate. OHLC30-26 (XAUUSD M30 high volatility) was flat in both scenarios; zero net is not evidence of an edge. All other completed rows had negative stress net. Coverage blocked OHLC30-03, 06 and 28 (daily gold holding-period calendar/coverage), and 24 and 25 (historical index cash adjustments). Blocked rows are not losses or proof of failure.

**Decision:** no promotion to tick replay, parameter optimization or holdout evaluation from this frozen family. Preserve all 30 outcomes, including the original detailed report and leaderboard, and do not repeat the batch for a better result. These are exploratory modeled OHLC fills with provisional calendars, unverified news, sampled equity, and cost/coverage limitations; they do not establish executable returns or FTMO readiness. The complete rules and existing local artifacts remain authoritative. No broader strategy-family rejection is inferred.

A separate [archived batch outcome](OHLC_SCREEN_30_ARCHIVED_BATCH.md) used another adapter and reported 28 completed, two blocked, no advancement. Do not conflate the two runs; overlapping results differ and adapter equivalence is not established.
