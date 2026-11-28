# Data, execution and FTMO | reviewed 2026-11-28

## Historical sources and audit

See **docs/MARKET_SELECTION.md** for the four provider mappings and the primary BI5 tick study. The screen command fetches exactly the frozen discovery hours. For an original 4 June 2019 UTC tick CSV, use the historical CSV audit below. Replace EURUSD with the instrument actually selected in the provider export. Historical DATA-001 is archived as the original gold-only pilot.

~~~powershell
.\.venv\Scripts\python.exe -m goldedge audit "C:\Data\EURUSD.csv" --source dukascopy --instrument EURUSD
~~~

Use an explicit UTC timestamp and two-sided quotes. The CSV audit accepts timestamp_utc/bid/ask ISO input or Gmt time/Bid/Ask with day.month.year millisecond precision. Save the original file and export metadata. The importer rejects invalid, crossed, out-of-order, wrong-day or nonfinite quotes. Ties and gaps stay visible. It records a checksum, declared symbol and native-price-unit spread. Calendar coverage and source identity need independent review.

## Broker calibration and costs

Dukascopy quotes are one venue's historical bid/ask. FTMO execution requires its own observations. A small same-clock overlap from a free FTMO trial can reveal spread and session differences. Archive the MT5 symbol specification with observation time, server/account type, account currency, contract size, lot step/min, tick size/value, session hours, commission formula and minimum, swap rates, rollover conventions and margin/leverage. Save quote snapshots and lawful demo deal records for latency, rejected orders and realised slippage. Mark unavailable fields unknown. Cross-check with the selected account's trade history. [FTMO Free Trial and account types](https://ftmo.com/en/how-it-works/) · [FTMO symbols](https://ftmo.com/en/symbols/)

The Phase 1 fill helper accepts chronologically validated quotes. Buy at the first eligible ask plus adverse slippage; sell at bid less adverse slippage. Require a timestamp strictly after the decision and at or after modeled latency. Expire the order if no fresh quote arrives by its deadline. Price distances are in instrument quote units. Convert size using the dated contract's cash value per quote-price unit per lot. Positions enforce minimum lot and lot step; the calling strategy must choose valid risk-sized lots. Use a contemporaneous conversion for non-account-currency P&L. Mark longs to bid and shorts to ask. Add signed carry and subtract the whole cash commission once. Ticks already pay the spread through the two sides.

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

On USD 100,000 initial capital, a midnight balance of USD 102,000 sets the next daily floor at USD 97,000. If marked equity reaches USD 96,999.99, the daily limit has been breached even if every trade closes profitably later. The helper implements the official below-floor comparison. The fundable-strategy study should flag equality for internal risk review. The Prague clock file is bundled for Windows DST reproducibility (Python tzdata 2026.6, IANA 2026f, included notices). Provider news rules cover selected USD events affecting all four candidates and selected EUR events affecting EURUSD, including stop and target executions in the restricted window. Check the rule snapshot for each stage. [FTMO news FAQ](https://ftmo.com/faq/can-i-trade-news/) · [FTMO account restrictions](https://ftmo.com/en/how-it-works/)

## Multi-instrument API

**goldedge.screen.source_quotes** supplies UTC, instrument-tagged bid/ask quotes from the selected historical hour. Feed integer divisors are separate from broker tick sizes and cash multipliers. The registered screen itself is invariant to price scale because it uses spreads relative to mid and log changes. Always verify conversion units before calculating account P&L.

**Contract.lots_for_risk** rounds down to the lot step using a cash budget, price-distance risk and profit-to-account currency rate. It returns zero for an untradeably small budget. **execution** validates order lots against the supplied contract, routes the correct symbol and rounds adversely to the contract tick. **Position.close_pnl** handles a full matching exit, account-currency commission and signed financing or dividend accruals. Post each cash flow once, either during the trade or at close. **account_equity** values the aggregate open book, checks mark age and uses contemporaneous conversion quotes. These interfaces cover linear contracts. Margin, partial fills and broker netting must be implemented and verified for a later end-to-end account simulator.
