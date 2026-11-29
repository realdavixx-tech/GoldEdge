# Research journal | 28 November 2026

| ID | Attempt or decision | Evidence and disposition |
|---|---|---|
| ENV | Build a clean CPython 3.13 environment | Host's default venv creation requested unavailable ensurepip. Phase 1 needs zero pip packages. Recreated with --without-pip and tested with CPython 3.13.5 on Linux. Windows script supplied; local PC run pending |
| ENG-001 | Audit invented two-sided ticks | Four quotes, one tied timestamp pair, one gap over 60 seconds. Mean quote-weighted spread USD 0.225 per oz. Fixture behaved as designed |
| ENG-001 | Inject a crossed quote into the same audit path | CLI returned nonzero and recorded the error with the rejected input's checksum. Both successful and failed attempts remain queryable |
| ENG-002 | Reproduce a block-bootstrap calculation | For the deliberately adverse synthetic fixture, seed 271828 produced 770 of 1,000 four-day paths breaching the daily floor. This is an engineering reference value |
| DESIGN | Reconcile engineering draft with the original project discussion | Before any market-data access, restored the proposed 2015–2021 / 2022–2023 / 2024–2026 split. The earlier software checkpoint used different example years. Reran both fixture audits and the risk smoke run. All six attempts retained |
| QA | Regression suite | 13 tests passed. Covers time boundaries, label purging, quote ordering, DST, fills, costs, intraday losses, reproducibility and preservation of failed results |
| DATA-001 | Audit an original XAU/USD tick export for 2019-06-04 UTC | Preregistered. Await the first real export and calendar/units review. There is no market P&L or FTMO pass-rate estimate |

**Next decision.** If the original CSV and calendar review agree, expand the audit to representative sessions, holidays, both DST transitions and periods of stress before selecting a strategy family. If they disagree, retain the error, log a versioned adapter or data-source change, and repeat the pilot.

**Append after each research session.** Record experiment and attempt IDs, predicted versus observed outcome, data and code identity, what failed, what was learned and the next decision. For full attempt records run **python -m goldedge history** inside the configured environment.

## Phase 0 methodology amendment | 28 November 2026

Davi changed the mandate to independent FTMO edge discovery across instruments. XAUUSD, EURUSD, US500 and US100 form the first research universe. The previous gold-only DATA-001 registration and engineering results remain in the registry for provenance. The active pilot and screen have new IDs.

- MARKET-000 retrieved original Dukascopy bid/ask ticks across all four instruments for the same development hour after the first datafeed hostname returned HTTP 503. The official www.dukascopy.com historical endpoint succeeded. The daily reference-price fallback (MARKET-REF-001) was retired before any comparative analysis of those series.
- MARKET-001 froze 20 first-Tuesday hours before inspecting comparative outcomes. The first acquisition hit HTTP 429 on part of the schedule. The partial run and its unavailable dates are retained. Cached inputs supported later recovery with backoff. The released snapshot contains per-date inclusion, counts, URLs and hashes.
- MARKET-002 froze the paired test and the family of six comparisons before inspecting the sample statistics. A comparison that misses its block-count requirement remains inconclusive.
- Confirmed instrument identity on fills, tick/lot sizing, account-currency P&L, stale/future FX rejection and shared portfolio valuation with regression tests. No strategy P&L, FTMO fill quality or pass probability has been established.

**Current empirical decision and exact sample coverage:** see docs/PHASE_0_RESULTS.md. Keep the four candidates pending broader historical coverage and broker calibration.

Release acquisition recovered 62 of 80 scheduled instrument-hours. Three later probes for the first missing hour returned HTTP 429 without a Retry-After value, including retries separated by at least 60 seconds. The original publisher links remain in the evidence for a later resume. Six common dates met the frozen thresholds. One complete two-date block remained for the formal paired analysis, below six required. No market was promoted or removed.


## MARKET-003 outcome and GOLD-001 protocol
User-reported embedded JForex results: 424/448 checksum-verified files; 24 missing (23 unverified empty responses and one manually investigated); zero invalid; 326 qualified and 98 QA failures. Original eight-stratum combined gate passed only 15 UTC in both regimes (12/20 pre-pandemic, 6/8 recovery); other common date counts at 02/08/19 UTC respectively 0/7/6 of 20 and 1/3/3 of 8. Overall inconclusive, no thresholds changed. XAUUSD 104/112, EURUSD 85/112, US500 43/112, US100 94/112 qualified. Round-trip shortfalls among failed hours: 8/8, 26/27, 56/57, 6/6 respectively; categories overlap. Quote availability is not actual FTMO fill probability. User reports manifest MARKET-003-cf0a073dc6354c138cd1c620f5aad3be/manifest.json; local retrospective ledger import pending. Evidence is user-reported, not independently reproduced. Gold prioritized for original objective and exploratory QA, not trading returns. GOLD-001 frozen before new acquisition: 112 windows on third Wednesdays Jan/Apr/Jul/Oct 2015–2021, four unchanged UTC hours and gates, separate archive. No holdout access, no trading hypothesis selected. See experiments/gold001.json.


## GOLD-001 outcome
User-reported qualification output: attempt 3eaeb11d-ce3a-4c8d-b518-06413bc00d6a, status coverage_gate_pass, all eight strata passed unchanged gate. Qualified counts at 02/08/15/19 UTC: pre-pandemic 14/19/20/18 of 20 each; pandemic/recovery 7/8/8/8 of 8 each. Total 102/112 (91.07%); 71/80 pre-pandemic and 31/32 pandemic/recovery. Remaining ten windows not yet classified from manifest in chat. The successful CLI output implies the SQLite finish call completed; local ledger and manifest have not been independently inspected. Combined descriptive XAUUSD count across MARKET-003 and GOLD-001 is 206/224, not a new confirmatory test. XAUUSD designated primary for data suitability and original mandate, not demonstrated return. No other markets ruled out permanently. No holdout accessed by these calendars. Next design a continuous-discovery ingestion pilot, audit boundaries, gaps, storage and throughput before scaling. No new acquisition authorized by this note; provider permissions and broker execution calibration remain outstanding.

## DATA-CONT-001 and DATA-CONT-002
User reports engineering_pass for attempt 845c9cb7-5757-42f0-8110-49a5235fef8f: 515264 ticks, five valid days, 29377293 raw bytes, 2563296 tick Parquet bytes, 1.89572 seconds conversion. Recurring ~3609-second gaps Mon–Thu, Friday last quote 21:59:56 UTC; closure classification unverified. No tied timestamp pairs. Local manifest not independently inspected. DATA-CONT-002 freezes 2557 calendar days (2015–2021), bounded serial requests and explicit missing evidence; no reserved-period access. Engineering accounting does not prove completeness. No strategy inference.

## DATA-CONT-002 completion and DATA-QA-001 design | 2026-11-29
Operator reported complete archive accounting (2176 saved, 369 weekend empty, 10 holiday empty, 2 reviewed empty, 0 pending) and verified checksums. Parallel attempt 44abfe93-04b1-45c2-988c-42307e33be72: 299464400 ticks, 17052970209 raw bytes, 1538381059 tick Parquet bytes, 154.6575272 s, 8 workers. Local registry and manifest reconciliation pending. Original sequential run interrupted; preserve it. Strategic roadmap added; DATA-QA-001 proposed before inspecting new distributions. Coverage thresholds remain unresolved, not fabricated. No new price data or strategy outcomes inspected.

## DATA-QA-001 registration and checkpoint | 2026-11-29
Operator reports 54 regression tests passed, local DATA-CONT-002 manifest SHA256 0203fd9cc189f90a53c4dbeafd9565dbf8d77f344ee51576ede75a1ab8819efa matches completed registry record. Partial attempt 43a38ee1-df48-4987-9b22-0e3076fce5be inconclusive and sequential 4252e589-610f-4fc1-bbbd-bee39886e05e KeyboardInterrupt retained. Operator reports DATA-QA-001 registered. Stage A implementation now verifies raw and derived artifact identities and reconstructs candles independently by integer UTC buckets, inventories ties, duplicates and gaps. It uses the existing strict CSV parser (not independently reimplemented). Stage result remains inconclusive for research suitability even with technical pass; session/coverage/spread/volume/volatility work outstanding. No reserved-period data or strategy outcomes accessed. Tests pending execution.
