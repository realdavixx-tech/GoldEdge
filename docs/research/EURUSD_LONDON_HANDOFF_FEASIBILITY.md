# EURUSD London Handoff Feasibility

1 December 2026 · E0 feasibility · outcome-blind · FTMO CFD 2-Step objective

## Acquisition status update · 2026-12-01

The operator confirmed Dukascopy authorization for the intended automated historical acquisition and private local archival. This supersedes the permission hold below; do not repeat the investigation unless a material restriction or conflicting term appears. The headless acquisition is implemented in a separate workstream and has started under frozen plan `FX-LONDON-DATA-001`. Preflight passed 21/21 hourly samples across EURUSD, GBPUSD and USDJPY; the seven EURUSD samples matched existing JForex ticks, timestamps, scaled bid/ask and binary32 volume exactly. No local GBPUSD or USDJPY JForex reference was available, so exact source equivalence for those two remains unverified. No annual coverage result is available yet. No direction, signal, return or strategy backtest has been calculated. See the [acquisition report](FX_LONDON_HANDOFF_DATA.md) and [headless runbook](../HISTORICAL_ACQUISITION.md) for hashes, command, status and remaining limits.

## Original feasibility decision (historical)

**At the time of this review, acquisition was deferred pending a source-rights gate.** The permission note available then was marked “not independently verified.” The operator's 2026-12-01 confirmation now supersedes that hold for the intended acquisition and private local archival; it is not an independent legal opinion. The prior archive also lacked peer pairs and London clock coverage, which the current acquisition is addressing.

The testable claim is price-based: GBPUSD down together with USDJPY up from 07:00 to 08:00 London indicates USD strength and predicts lower EURUSD through a fixed 09:30 London exit; the reverse alignment predicts higher EURUSD. The claim is that this consensus may add to EURUSD’s own preceding-hour direction. This does not establish institutional trading, inventory pressure or a London participant cause. Harris motivates measuring price and immediacy costs without asserting hidden inventory; Chan motivates causal as-of joins, matched own-price comparison and dependence-aware power; Carver requires later account-path, not forecast-only, evaluation. No EURUSD directional outcomes or peer-agreement rates were examined.

## Existing data and timing

The two expanded manifests contain a 28-date quarterly Tuesday sample with 112 rows per symbol across EURUSD, XAUUSD, US100 and US500. MARKET-003 records 85/112 eligible EURUSD sample rows across its four tested UTC hours. Neither manifest contains GBPUSD or USDJPY. The sample requests UTC hours 02, 08, 15 and 19. A UTC 08:00 hour is only a partial hold-window slice in winter and mostly after the planned exit in British Summer Time; it cannot qualify 07:00–09:30 London. No full discovery-day peer archive was identified.

The existing GoldEdgeBulkCollector is a usable collection template, not a ready acquisition job. It is hard-coded to four other instruments, 28 quarterly sample dates, four UTC hours and batches of at most four requests. It writes bid/ask ticks with epoch-millisecond timestamps converted to UTC ISO and SHA-256 files. It does not record local quote-receipt times.

Dukascopy’s historical export page advertises free CSV history from tick to monthly intervals with bid, ask and volume. JForex IHistory exposes time-window tick requests. The JForex tick guide documents millisecond formatting in GMT and inclusive request endpoints; the local manifest records UTC ISO timestamps. Convert each London date with the Europe/London timezone database, persist UTC epoch milliseconds, and enforce half-open archive intervals so inclusive API endpoints do not duplicate boundary ticks. The Dukascopy FAQ says archived history is best bid/ask, not historical level-two depth. Historical JForex quotes are a Dukascopy feed, not FTMO’s executable feed. The Dukascopy documentation also distinguishes historical LIVE-source quotes from DEMO real-time quotes.

**Rights as assessed at the time (superseded for acquisition start).** The earlier MARKET-003 note was a user attestation marked “not independently verified,” and the review identified questions about automated access, local archival, commercial use and external-platform research. On 2026-12-01 the operator confirmed authorization for the intended automated historical acquisition and private local archival. That confirmation is the authorization basis for this run; it is not an independent legal opinion and does not establish funded-account suitability, commercial deployment or redistribution rights. Do not repeat the permission investigation unless a material restriction or conflicting term appears. No purchase is required or authorized.

## Minimum data and qualification plan

The operator-confirmed, data-only acquisition now covers discovery data for 2015–2021:

- EURUSD, GBPUSD and USDJPY bid/ask ticks on the discovery weekday calendar.
- Per London date, retrieve 06:55–09:35 Europe/London. The 07:00–08:00 observation and 08:00–09:30 planned holding window remain unchanged. The five-minute margins support boundary freshness and a late-exit diagnostic only.
- Resolve local times to UTC separately for each date. The core window is 07:00–09:30 UTC in winter and 06:00–08:30 UTC in summer. The buffered retrieval window is 06:55–09:35 UTC in winter and 05:55–08:35 UTC in summer. Do not treat 08:00 UTC as 08:00 London year-round.
- Reuse the current JForex collector, output convention, hashes and explicit empty/error statuses. First verify exact JForex instrument identifiers and earliest tick metadata for all three pairs; earliest-tick metadata alone does not establish daily completeness. Keep every request within 2015–2021. If provider memory or request limits require it, split the same fixed window into bounded chunks; do not sample days or replace missing quotes.
- During timing qualification, expose only per-date source status, timestamp order, maximum gap, boundary quote age and joint readiness. Do not compute or reveal signed pair changes, EURUSD returns, strategy labels or P&L.

For each of 07:00 and 08:00, use only each pair’s latest quote at or before the boundary, with a proposed maximum age of 10 seconds to freeze before preregistration. For entry, use the first EURUSD executable-side quote after 08:00 plus the frozen delay. Request the exit at 09:30 London and use a later executable quote only under the frozen exit policy. No future interpolation, price carry or silent date deletion. Retain missing and stale dates in the denominator. Preserve the prior proposal’s gate of at least 95% joint timing readiness in every discovery year. The full timestamp audit must also prove no DST fold/gap error and report readiness by year without price signs.

The vendor tick timestamps are event times; they do not reveal when GoldEdge or FTMO received those ticks. Historical data therefore cannot establish live cross-pair arrival order or order latency. A causal historical test can use backward as-of joins and fixed delay stresses, but FTMO signal-feed equivalence requires a separately authorized, non-trading live-clock qualification later. Use only a permitted FTMO read-only source if the same three input symbols are available there.

## Costs and account fit

Use these as scenarios, not measured execution quality:

| Component | Lower-bound scenario | Conservative scenario |
|---|---|---|
| Price side | Buy at ask and sell at bid on entry and exit; spread is embodied once per fill | Same sides at the first quote after the stressed delay; do not add latency movement twice |
| Commission | $2.50 per lot per side, or $5 per round trip, using the published FTMO FX rate as a provisional current reference | Same fee at the exact risk-sized volume; verify current symbol/account specification and fee currency before freezing |
| Latency | FTMO’s documented simulated server delay up to 200 ms, plus measured platform/network delay | Reprice at 1, 5 and 15 second delay shocks as explicit sensitivities, not latency estimates or tuning choices |
| Slippage | No residual beyond quote-side price and delayed repricing; this is a cost floor | Add separately measured p95 adverse fill residual; until it exists, also report a one-full-spread-per-fill stress without presenting it as observed slippage |
| Exit availability | Fixed 09:30 request plus measured delay | Inspect quotes through 09:35. If no executable quote exists by then, mark unresolved and carry exposure to the next valid quote in the account-path stress. Never assign zero P&L or a fill at the last quote |
| Financing / currency | No planned overnight financing if the fixed exit completes | Apply actual swap if an exit failure carries past rollover. Apply the current 0.7% realized-P&L conversion adjustment only if USD profit currency differs from the FTMO account currency |

The $2.50 FX commission is the last published general schedule located for FTMO CFD accounts; its 2025 update states $2.50 per lot per side, and the April 2026 rollout applied the execution model to all active account types. FTMO says its simulated server delay can reach 200 ms and that slippage can be positive or negative. Its current symbol specifications and size bands are dynamic, so the exact EURUSD band, order-size mapping, commission currency and account-currency conversion must be snapshotted at preregistration. A 20-day read-only spread/freshness pilot is described separately in COST-001 and requires its own permission; it is not part of this review and no FTMO quote data were collected. Historical Dukascopy spreads are not a proxy for FTMO fills.

A completed intraday exit avoids scheduled overnight carry. The missing-exit case does not. The 2-Step objective is 10% in Phase 1 and 5% in Phase 2, with 5% maximum daily loss, 10% maximum loss and four minimum trading days. Current FTMO terms allow selected-news trading during Challenge and Verification, but Standard FTMO Accounts restrict execution for two minutes before and after specified releases on affected instruments; Swing accounts are exempt. A GBP/USD or USD/JPY signal can therefore be usable during evaluation yet produce a funded Standard entry or 09:30 exit restriction. Freeze the exact restricted-event calendar and abstention policy. An at-most-once-per-weekday design can satisfy the minimum-day count only if it actually produces enough eligible days; the signal rate is unknown. A later FTMO suitability decision must report target-before-loss probability, breach probability, unresolved paths and time to target under fixed risk. Conventional Sharpe or net expectancy alone is insufficient.

## Synthetic power screen

This uses no market observations. The discovery ceiling is 1,827 weekdays before holidays and data exclusions. Define peer agreement rate A, own-EURUSD-direction disagreement B conditional on agreement, missingness M and daily AR(1) dependence rho. A conservative screening approximation for informative paired contrasts is:

n_eff = 1,827 × A × B × (1 − M) × (1 − rho) / (1 + rho)

The effect-size example d = 0.20 is an assumed standardized after-cost paired difference per informative contrast day, not an economic forecast or adopted hurdle. Normal-approximation power is shown for one prespecified primary test at one-sided 5%; actual preregistration must use the frozen protocol’s day-block resampling and Holm correction across the declared family.

| Scenario | A / B / M / rho | Expected raw contrasts | Effective contrasts | 80% MDE in SD units | Power if d = 0.20 |
|---|---:|---:|---:|---:|---:|
| Low opportunity, high attrition | 0.35 / 0.20 / 0.30 / 0.40 | 128 | 38 | 0.401 | 34% |
| Central planning case | 0.50 / 0.35 / 0.15 / 0.20 | 320 | 181 | 0.185 | 85% |
| High opportunity, low attrition | 0.65 / 0.50 / 0.05 / 0.00 | 594 | 564 | 0.105 | 99.9% |

At the central assumptions, changing only one factor gives effective contrasts of 127/181/236 as peer agreement ranges 35/50/65%, 104/181/259 as benchmark disagreement ranges 20/35/50%, 202/181/149 as missingness ranges 5/15/30%, and 272/181/116 as rho ranges 0/0.2/0.4. If three primary claims instead enter a family, a conservative first Holm threshold reduces the central d = 0.20 power to about 71%. Year-by-year effective counts would be much smaller than the pooled seven-year count.

The central case only clears the 80% screen for a hypothetical d = 0.20 with one primary test and the assumed dependence. If the economically useful after-cost effect is smaller, if the opportunity rates are lower, or if the Holm family is wider, discovery may be underpowered. No actual agreement rate, contrast count or power was estimated.

## Preregistration blockers and next steps

1. **Acquisition authorization:** the operator confirmed permission for this automated historical retrieval and private archive on 2026-12-01. Use the approved direct legacy hourly endpoint. Revisit only if a material restriction or conflicting term appears. Do not infer funded-account suitability or publication rights.
2. **Availability and timing:** the frozen three-pair discovery acquisition is in progress. Produce a timestamp-only annual readiness report from its completed data. If any year misses 95% joint readiness, stop before any directional evaluation; preserve the result and all missing intervals.
3. **Causal and execution definition:** freeze peer sign convention, EURUSD-own-direction comparator, zero/conflict/missing abstentions, dated UK/EU/US release timestamps, FTMO restricted-event mapping for EURUSD and both signal pairs, maximum quote age, entry expiry, fixed exit request and actual account currency. Historical feed times cannot supply receipt latency.
4. **Costs and hurdle:** capture the exact FTMO account/symbol contract snapshot, then define the minimum useful net USD/day effect and a funded-risk budget before outcomes. Specify the lower-bound, delay, residual-slippage, spread and unresolved-exit cases above. Do not calibrate spread or slippage from a fitted price series.
5. **Power:** rerun only a synthetic block-resampling calculation at the frozen economic hurdle, with the complete Holm family, event clustering, missingness and the protocol’s 2/5/10/20-day blocks. Advance only if the planning power gate is met without accessing validation or reserve outcomes.
6. **Execution readiness:** reuse the existing quote collector, timing QA, COST-001 read-only pilot and BT-001 single-instrument executable-side replay. Later engineering must provide a past-only three-symbol join and feed a fixed EURUSD event stream into replay. Current replay handles explicit latency and unresolved exits, but does not itself generate this cross-symbol signal or certify FTMO account paths.

Preserve HYP-002 and HYP-004 as rejected and closed. Keep the opening-auction candidate and M03 slow momentum in the deferred backlog. M09 remains supporting cost/volatility research. The frozen partitions remain 2015–2021 discovery, 2022–2023 walk-forward, 2024–2026 sealed final and 2027 onward reserve/prospective only under an approved frozen procedure. This review acquired no data, examined no candidate directional outcomes, ran no backtest and placed no orders. One overbroad text search unexpectedly surfaced an unrelated pre-existing HYP-004 outcome fragment in tool output; it was excluded from this review and not repeated or used. No hypothesis was reopened.

## Sources

- [Dukascopy historical export](https://www.dukascopy.com/swiss/english/marketwatch/historical/)
- [Dukascopy JForex API terms](https://www.dukascopy.com/swiss/docs/api/index.php)
- [Dukascopy JForex tick history API](https://wiki.dukascopy.com/en/development/strategy-api/historical-data/history-ticks/)
- [Dukascopy JForex historical-data overview](https://wiki.dukascopy.com/en/development/strategy-api/historical-data/overview-historical-data)
- [Dukascopy FAQ on historical price data](https://www.dukascopy.com/swiss/english/about/faq/)
- [Dukascopy first-tick metadata API](https://www.dukascopy.com/client/javadoc3/com/dukascopy/api/IDataService.html)
- [Dukascopy general website terms](https://www.dukascopy.com/swiss/english/legal-pages/terms-of-use/)
- [FTMO execution infrastructure and delay](https://ftmo.com/en/faq/how-does-the-ftmo-technical-infrastructure-work/)
- [FTMO FX commission update](https://ftmo.com/en/blog/trading-updates/trading-update-25-sep-2025/)
- [FTMO conversion adjustment](https://ftmo.com/en/blog/trading-updates/trading-update-28-jul-2026/)
- [FTMO 2-Step objectives](https://ftmo.com/en/comparison-table/)
- [FTMO selected-news restrictions](https://ftmo.com/faq/can-i-trade-news/)
- [FTMO execution-model rollout to active accounts](https://ftmo.com/en/blog/trading-updates/trading-update-16-apr-2026/)
- [COST-001](COST_001.md) · [BT-001](BT_001.md) · [accessible-data proposal](ACCESSIBLE_DATA_STRATEGY_DISCOVERY.md)

\n
