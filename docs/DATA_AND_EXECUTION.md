# Data, execution and FTMO | reviewed 2026-11-28

## DATA-001 | first real-data task

**Question.** Can we reconstruct a trustworthy executable gold quote for one historical day? Use Tuesday 4 June 2019 UTC, selected in advance from the discovery period. This is an ingestion and coverage check. One day cannot establish typical costs or an edge.

1. Open Dukascopy's Historical Data Export. Select **XAU/USD (gold versus US dollar)**, **tick**, **CSV**, **UTC/GMT** and **2019-06-04** only. Export both bid and ask on each tick. Save the original download without reformatting. If compressed, keep the archive and use its decompressed CSV for the pilot. Save the export selections, UTC download time and provider name beside the raw file. Inspect the provider's applicable terms for the intended use before expanding or distributing data. [Official export widget](https://www.dukascopy.com/api/data/get/historical-data-export) · [Historical export FAQ](https://www.dukascopy.com/swiss/english/marketwatch/historical/?ibref=1045)
2. The adapter accepts **Gmt time, Ask, Bid** (by name) with timestamps **DD.MM.YYYY HH:MM:SS.sss**, or canonical **timestamp_utc,bid,ask** with explicit UTC ISO timestamps. The source must affirm UTC. An export labelled **Local time** requires an audited adapter for its actual offset and DST convention. Preserve original bytes, exact instrument selection and schema. Never infer timezone or units solely from a plausible price. The source and symbol supplied to the CLI are declarations.
3. Run the audit from the GoldEdge folder. Replace the example path with the original CSV location.

~~~powershell
.\.venv\Scripts\python.exe -m goldedge audit "C:\Data\XAUUSD-2019-06-04.csv" --source dukascopy
~~~

4. The journal stores the raw SHA-256, byte count and QA evidence, or the failure. Archive keys are hashes of the original CSV. The parser preserves source ordering and counts timestamp ties. It rejects crossed, nonfinite or nonpositive quotes, wrong dates and backwards timestamps. It reports locked spreads, adjacent identical quotes, gaps over 60 seconds, first/last tick and quote-weighted mean/max spread. Long gaps and zero spreads require investigation against the trading calendar. A clean parse alone cannot establish coverage. Inspect independent provider examples for plausible USD per troy ounce units, end-of-day coverage and bad-scale shifts.
5. Before broad ingestion, document exact sessions, scheduled breaks, holidays, DST, expected versus observed hourly coverage and suspicious repeated/locked quotes. Record time-weighted spread percentiles by session, including their weighting and stale-quote cutoff. Review different regimes and a sample of changing schemas. Never fill closed markets, silently sort corrupt files, forward-fill gaps for execution, or remove wide spreads to improve results. Use immutable daily partitions; later add compact Parquet only once volume warrants a dependency and a locked environment.

## Broker calibration and costs

Dukascopy quotes are one venue's historical bid/ask. FTMO execution requires its own observations. A small same-clock overlap from a free FTMO trial can reveal spread and session differences. Archive the MT5 symbol specification with observation time, server/account type, account currency, contract size, lot step/min, tick size/value, session hours, commission formula and minimum, swap rates, rollover conventions and margin/leverage. Save quote snapshots and lawful demo deal records for latency, rejected orders and realised slippage. Mark unavailable fields unknown. Cross-check with the selected account's trade history. [FTMO Free Trial and account types](https://ftmo.com/en/how-it-works/) · [FTMO symbols](https://ftmo.com/en/symbols/)

The Phase 1 fill helper accepts chronologically validated quotes. Buy at the first eligible ask plus adverse slippage; sell at bid less adverse slippage. Require a timestamp strictly after the decision and at or after modeled latency. Expire the order if no fresh quote arrives by its deadline. Price distances are USD per ounce. Compute exposure as verified ounces per lot times accepted lots, round lots down to the allowed step and reject sizes below minimum. The arithmetic helper consumes ounces; the lot and margin adapter is future work. Mark longs to bid and shorts to ask. Add signed carry and subtract the whole cash commission once. Ticks already pay the spread through the two sides.

**Worked example, invented costs.** Buy 10 oz at 1500.20, exit at a bid of 1500.00, pay USD 1.00 round trip plus USD 0.50 financing. Net P&L is −USD 3.50. The USD 2.00 spread cost is already in the price change.

Before performance research, specify session-dependent latency, missed fills, pauses, slippage by order type and stressed spread/commission. Fit on independent calibration data or training windows. Stress wider spreads at a fixed mid, adverse slippage, shifted decision latency and missed entries. Keep stop orders directional and price gaps at the first executable quote beyond a trigger. Limit orders need a conservative fill/queue assumption. Without order-book evidence defer size or order types that need it. Attach scenario assumptions and seeds to the run. Treat historical unobserved FTMO costs as scenarios. No claim of historical FTMO fills is available.

## FTMO profile v1

Working profile is USD **2-Step Standard**, an illustrative USD 100,000 initial balance for engineering only. Source snapshot is 28 Nov 2026. Recheck rules, instrument settings, account type and account-specific agreement before a qualification study. [Official Trading Objectives](https://ftmo.com/en/trading-objectives/)

| Item | Model or required behavior |
|---|---|
| Daily equity floor | Prague-midnight balance less 5% of initial capital. First day starts at initial balance. Evaluate on each quote/account event and at reset |
| Overall equity floor | Fixed 90% of initial capital for each evaluation phase |
| Equity | Marked open P&L and posted cash flows, including fees and swap, accounted for once |
| Profit target | Challenge 10%, Verification 5%, all positions closed. Start Verification from initial capital |
| Trading days | At least four distinct Prague dates with a position opened, in each evaluation phase |
| Internal risk | Set an earlier internal stop before the official floor, sized to cover gaps and costs. Select and freeze buffers on development data. A stop cannot guarantee a fill price |
| News/holding | Evaluation permits news and weekend holding subject to applicable practices. Subsequent Standard account has selected-news execution and market-close restrictions. Model the intended later account separately |

On USD 100,000 initial capital, a midnight balance of USD 102,000 sets the next daily floor at USD 97,000. If marked equity reaches USD 96,999.99, the daily limit has been breached even if every trade closes profitably later. The helper implements the official below-floor comparison. The fundable-strategy study should flag equality for internal risk review. The Prague clock file is bundled for Windows DST reproducibility (Python tzdata 2026.6, IANA 2026f, included notices). Provider news rules cover selected USD events affecting XAUUSD, including stop and target executions in the restricted window. Check the rule snapshot for each stage. [FTMO news FAQ](https://ftmo.com/faq/can-i-trade-news/) · [FTMO account restrictions](https://ftmo.com/en/how-it-works/)
