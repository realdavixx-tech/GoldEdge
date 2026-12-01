# GoldEdge status � 2026-12-02

## Active milestone � automated discovery data acquisition
- Operator-confirmed Dukascopy authorization for intended automated historical acquisition and private local archival, stated 2026-12-01. No permission reinvestigation absent a material restriction or conflicting term.
- Direct hourly BI5 preflight passed: FX 21/21 samples with 7/7 exact EURUSD/JForex comparisons; US100 7/7 samples with 7/7 exact JForex comparisons. No local GBPUSD/USDJPY JForex reference was available. No AWS Requester Pays S3 access or paid source was used.
- At the 2026-12-01 23:43 UTC checkpoint, active FX attempt `9a007e26-6111-4d87-8b03-ea9e057b70b5` had 734/21,924 verified source hours (EURUSD 246 files, GBPUSD 246, USDJPY 242), 3,286,247 ticks total and 17,711,170 B. Active US100 attempt `38037562-17d2-456b-b5c9-ee9aa62f5307` had 709/41,998 verified hours, 1,734,989 ticks and 9,146,353 B. Twelve FX and five US100 empty files remain unverified, not closures.
- The headless launcher now retries transient transport/HTTP failures across up to five bounded resume rounds with backoff. It stops on restrictions, non-retryable errors, long provider wait instructions, or unresolved empty/404 responses. Verified files remain resumable after network interruptions, crashes or restarts.
- Latest completed partial QA: FX 55/261 joint-ready in 2015, zero in later years, 55/55 exit proxies among ready days; the 95% annual gate remains inconclusive pending data. US100 26/261 complete sessions in 2015, zero later; zero duplicates in partial files. Its missing-hour total fix has passed a synthetic regression; the saved QA report predates the fix.
- Combined storage estimate remains 50.03 GB with headroom; 518 GB was free at the latest disk check. Private acquisition data stay under `C:\GoldEdge\local\historical-acquisition`, outside Git. Full engineering regression after the latest code changes: 304 passed, 1 skipped.
- No directional features, returns, strategy backtests, parameter optimization, reserved data access or orders. 2015-2021 discovery only; 2022-2023 walk-forward, 2024-2026 sealed evaluation, and 2027+ reserve untouched. HYP-002 and HYP-004 remain rejected and closed.

## Current state
- Phase 1 core infrastructure operational on Windows, CPython 3.13.17 x64, C:\GoldEdge. Original Git history restored, private GitHub repository synchronized, ChatGPT read/write access verified. PR #1 merged; first Windows/Linux CI run passed.
- Local test suite: 35/35 passed in 0.206 s (user-reported after MARKET-003 integration). Earlier synthetic smoke attempt 0ebb3691-bc74-4085-b944-77f728297a03 completed; 1,000 invented paths, not trading evidence.
- FTMO-Demo USD 100,000 demo, leverage 1:100. MT5 build 6361, API 5.0.6231, NumPy 2.5.5. Both automated trading protections verified by user. Read-only broker contract scanner successfully executed.
- Snapshot observed 2026-11-28 21:58:54 UTC, stored locally under local/broker/. User-reported observations:

| Instrument | Broker symbol | Contract size | Tick size | USD tick value/lot | Min/step/max lot |
|---|---|---:|---:|---:|---|
| XAUUSD | XAUUSD | 100 | 0.01 | 1 | 0.01/0.01/100 |
| EURUSD | EURUSD | 100000 | 0.00001 | 1 | 0.01/0.01/50 |
| US500 | US500.cash | 1 | 0.01 | 0.01 | 0.01/0.01/1000 |
| US100 | US100.cash | 1 | 0.01 | 0.01 | 0.01/0.01/1000 |

All spreads floating. Weekend snapshot only; margin zeros not proof of zero margin, no commission, sessions, execution latency, slippage or dividend adjustment verified. No quote sample or order submissions.
- Phase 0 remains inconclusive: 62/80 scheduled hours retrieved; 6/20 common eligible dates versus 12 required. All four markets remain eligible. See docs/PHASE_0_RESULTS.md.
- No strategy validated, no capital committed. Preserve 2015–2021 discovery, 2022–2023 walk-forward, 2024–2026 sealed final test.

## Tick pilot
- BROKER-PILOT-001: fixed 2027-01-04 15:00–16:00 UTC, manual capture after 16:05 UTC. Engineering only, no price analysis. Preserve original holdout. Windows preflight passed: FTMO-Demo build 6361, all four symbols available, market_data_requested=false. See docs/BROKER_TICK_PILOT.md. Real pilot remains pending.

## Expanded discovery
- MARKET-003: 28 fixed dates, four UTC hours, four instruments (448 instrument-hours). Two historical regimes. New coverage-only gate; previous inconclusive study unchanged. Offline canonical CSV importer, source provenance and SHA-256 manifests implemented; calendar-only preflight passed (28 dates, 448 instrument-hours, market_data_read=false). No new observations acquired. See docs/EXPANDED_DISCOVERY.md.
- Historical note: on 2026-11-28 the operator reported intended use permitted and the prior MARKET-003 record still listed independent license verification as outstanding. The 2026-12-01 operator confirmation supersedes that hold for the intended automated acquisition and private archive. See docs/HISTORICAL_ACQUISITION.md.
- Expanding, three-year and one-year training windows proposed for inner development comparison; outer/lockbox unchanged. Freeze selection rule and trial family before any strategy runs.

## Next actions
1. Verify commission terms and broker sessions for the exact account. Recheck specifications on an open market.
2. Tick pilot local tests and preflight complete; actual capture pending until registered January window. Keep 2024–2026 sealed. Register the full spread calibration protocol separately, after engineering QA and before collecting representative observations. No orders.
3. Monitor the FX-LONDON-DATA-001 and US100-DATA-001 headless runs with `scripts/historical-acquisition.ps1 -Action status`; resume after interruption as documented in docs/HISTORICAL_ACQUISITION.md. Review unverified intervals and annual QA before any outcome review. No directional evaluation is authorized by this data acquisition.
4. Evaluate all-in costs, freshness and risk-sized lot granularity across all four candidates. No selection without adequate evidence.

## Open methodology question: regime change
- User raised potential post-COVID structural changes. Proposed review: compare fixed historical regimes and predeclared expanding versus rolling training windows inside chronological walk-forward validation. Require recent out-of-sample evidence; do not select window or regime thresholds using the final lockbox. No partition change authorized or implemented, no new market prices examined. Decide and register procedure before expanded research.

## Operating rules
- PROJECT_MASTER.md defines the mandate; RESEARCH_JOURNAL.md and experiments/registry.sqlite3 preserve experiments.
- Keep credentials and raw data local. Do not publish broker credentials or account identifiers. Existing SQLite registry remains tracked; avoid parallel writes and review metadata before pushing.
- CI runs synthetic/unit tests only, not market downloads, smoke runs against the committed registry, or holdout access.
- Medium for routine setup and coding; High for preregistration, statistical design and final validation. Remind user before switching.
- Update this status after milestones, distinguish verified results from pending work, and retain negative findings.

## Historical source review — 2026-11-28
- Dukascopy official historical export explicitly describes free tick CSVs for backtesting (https://www.dukascopy.com/swiss/english/marketwatch/historical/); general terms limit downloads to personal noncommercial use (https://www.dukascopy.com/swiss/english/legal-pages/terms-of-use/). Seek written clarification for local archival, automated acquisition and eventual personal FTMO use. HistData lists all four candidate categories and bid/ask Generic ASCII ticks (https://www.histdata.com/f-a-q/); exact venue, coverage and rights need qualification. TrueFX explicitly supports internal historical FX use (https://www.truefx.com/truefx-terms-and-conditions/) but is not a complete four-market replacement. No new price data acquired.
- The operator's 2026-12-01 authorization confirmation supersedes the earlier permission hold for intended automated acquisition and private local archival. Do not repeat the permission investigation unless a material restriction or conflicting term appears. Broader FTMO/commercial deployment and redistribution rights remain unknown.

## Latest milestone (supersedes earlier pending-acquisition notes)
- MARKET-003 embedded JForex acquisition finished: user reports 424/448 verified files, 326 qualified, 98 QA failures, 24 missing, zero invalid. Combined gate inconclusive (2/8 strata pass). See RESEARCH_JOURNAL.md for counts and failure analysis. Local retrospective SQLite record pending.
- GOLD-001 protocol frozen in experiments/gold001.json on development branch before acquisition. Gold-only confirmatory data-quality screen, not trading evidence. Use separate local/gold001 archive and jforex/GoldEdgeGoldCollector.java. Register locally before running. Java desktop compilation, CI and local execution pending. New holdout data not requested. Broker calibration remains outstanding.
- Next: merge after review, register the new experiment and import the prior manifest into the local ledger, verify a four-request collector pilot, then complete 112 scheduled windows and qualify. Only proceed under applicable data-use authorization; user attestation is not independent verification.

## Latest milestone: GOLD-001 passed
- User reports GOLD-001 attempt 3eaeb11d-ce3a-4c8d-b518-06413bc00d6a passed all 8/8 strata, 102/112 hours qualified. XAUUSD primary research instrument for data suitability; no validated strategy. See RESEARCH_JOURNAL.md. Local manifest and ledger not independently inspected.
- Next: preregister a continuous-discovery engineering pilot before acquisition. Test full-day requests, UTC boundaries, weekend/session gaps, resumability, storage and throughput; preserve missingness and original data. Scale only after pilot and applicable source permissions are confirmed. Keep 2022–2023 and 2024–2026 reserved. No change to broker pilot or execution calibration requirements.

## HYP-004 recovery completed | 2026-11-30
Locally reconciled linked recovery attempt `3944eee1-459f-4fb9-a9cb-75a94e7172f0`: registry status `rejected`; report SHA-256 `8e4ce46c35c37f79008dc5ae7339d01ff66d88811ef5b8bb0541d7049b366988`; all seven artifact hashes verified against local files. Base/stress breakout net −$6,893.80/−$14,831.30. Paired, positive-net and drawdown risk gates failed; integrity and sample gates passed. Original interrupted attempt and partials remain preserved. No strategy validated; no FTMO suitability or deployment approval. See docs/research/HYP_004_RESEARCH_RECORD.md. Do not rerun or open reserved data.
