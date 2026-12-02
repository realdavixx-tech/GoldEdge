# Discovery data qualification

This report covers the 2015–2021 discovery partition. It records source integrity and whether the data meet the frozen timing or session requirements for their intended use. The operator confirmed Dukascopy authorization for private local historical research on 2026-12-01.

## Desktop export import

The desktop staging tree contained 53,225 binary exports and the same number of SHA-256 sidecars. It contained 7,073 distinct empty hours, all with synchronous retrieval markers. The two operational counters reconcile to the binary path count. Source keys are instrument and UTC hour and are reconciled independently against the frozen schedules, BI5 and SDK artifacts. A staging checksum establishes file integrity. The four exact desktop proof samples and any overlapping verified records establish format and source agreement. Desktop exports have their own provenance label. A second comparison against the existing native SDK cache found 446 exact overlapping hours with no differences, including 30 desktop exports, 123 decoded BI5 hours and 293 SDK imports.

Run the offline import only while the desktop collector and SDK workers are idle. It uses their locks, snapshots the existing SQLite registry with the SQLite backup API, and registers the qualification as a new attempt on each frozen plan. Native source and Parquet writes are atomic and resumable. Existing valid files and sidecars are preserved.

```powershell
Set-Location C:\GoldEdge-throughput
$env:GOLDEDGE_REGISTRY_DB = 'C:\GoldEdge-historical-acquisition\experiments\registry.sqlite3'
$env:POLARS_MAX_THREADS = '6'
& 'C:\GoldEdge\.venv\Scripts\python.exe' -u -m goldedge.desktop_qualification 'C:\GoldEdge\local\historical-acquisition'
```

The FX calendar uses the frozen Europe/London clock and the US100 calendar uses America/Chicago. An empty marker alone does not establish a closure. The early US100 empty hours cluster around the preceding evening and early UTC hours through early 2018. Dated notices show examples of a 06:00 or 07:00 GMT reopening on older dates. The current published schedule starts at 17:00 Chicago time. These observations support investigating a historical schedule change. The notices confirm specific named closures, while other empty hours remain subject to a dated schedule or independent recovery check. Preserve the frozen denominators. [Current JForex schedule](https://wiki.dukascopy.com/en/manuals/jforex4-desktop/trading-sessions/) · [2016 Presidents Day notice](https://www.dukascopy.com/swiss/english/full-news/beware-of-reduced-liquidity-on-monday-15-february-due-to-us-market-closure-on-presidents-day-/) · [2017 Thanksgiving notice](https://www.dukascopy.com/europe/english/about/ournews/us-thanksgiving-holiday-trading-hours-dbl200902/)

## XAUUSD and US500

The existing local XAUUSD DATA-QA-001 integrity report verified 299,464,400 records in 2,176 converted UTC days and found zero duplicate excess records and zero integrity failures. Its spread/activity companion counted 41,352 nonempty UTC hours, zero zero-spread quotes and mean quoted spread USD 0.323. It flagged 6,220 internal gaps over 60 seconds. Of 381 dates without a verified saved day, 16 overlap the provisional open schedule. These overlap counts are diagnostics. Integrity report SHA-256 is `c45cd4214300ae4992b5703197a5c8f37a3f63367e1d7c2c196c49befccca366`. [DATA-QA-001](../DATA_QA.md)

For a new preregistered discovery experiment with matching clocks, the verified XAUUSD archive is usable within the historical windows whose timing gates already passed. HYP-COV-002 verified 5,377 of 5,481 New York entry slots at 09:30, 10:30 and 11:30, each with a 30-minute observation and planned hold. All ready slots had a timely exit proxy. ORB-COV-001 verified 1,800 of 1,827 days for its 09:30–10:00 New York range, 10:00–11:00 observation and noon exit. Both met all seven annual timing gates. General full-session suitability remains inconclusive and HYP-002/HYP-004 remain rejected and closed. [HYP-COV-002](../HYP_002_DESIGN.md) · [ORB-COV-001](ORB_COV_001.md)

US500 has 43 of 112 qualified sampled hours in the independent MARKET-003 audit, with 57 QA failures and 12 missing. No full discovery session coverage or strategy approval is established. [Market data inventory](OPENING_AUCTION_FEASIBILITY_AUDIT.md)

## Backtesting readiness

| Capability | Classification | Evidence and scope |
|---|---|---|
| Tick bid/ask execution | Implemented and tested for one instrument | Side-aware quote fills, latency window, quote order and gap stop semantics in execution tests |
| Multi-instrument causal signals | Missing | FX qualification computes timestamp synchronization only. No causal feature builder or multi-instrument replay over the eligible panel was identified |
| Transaction costs and slippage | Implemented and tested as a model | Spread through side fills, parameterized commission and adverse slippage. Instrument-specific empirical calibration is still separate |
| Stop loss and take profit | Partially implemented | A stop triggers at the observed quote and can slip through a gap. The canonical replay supports timed exits and lacks a tested take-profit trigger |
| Simultaneous positions | Missing | Canonical account replay allows one active order. Shared execution compares separate arms |
| Account-level marked equity | Implemented and tested for one instrument | Observed liquidation marking, P&L booking, equity floor, peak and drawdown. Concurrent portfolio marking is absent |
| FTMO daily and total loss limits | Partially implemented | Both fixed 2-Step limits and exact equality are unit tested. The observed account replay has a single fixed floor and lacks end-to-end multi-position Prague-reset rules |
| Chronological validation | Implemented and tested as infrastructure | Calendar partitions, forward folds and purge rules have synthetic tests. Application depends on a new frozen experiment |
| Portfolio-level risk | Missing | Position caps and observed one-instrument equity do not cover simultaneous exposures, shared capital or common shocks |

Audit references are `goldedge/execution.py`, `goldedge/account_replay.py`, `goldedge/risk.py` and the matching synthetic execution, account and infrastructure tests.

| Year | XAUUSD nonempty UTC hours | Verified ticks | Verified days / calendar days |
|---|---:|---:|---:|
| 2015 | 5,905 | 25,767,375 | 311 / 365 |
| 2016 | 5,912 | 46,200,033 | 310 / 366 |
| 2017 | 5,885 | 45,836,980 | 309 / 365 |
| 2018 | 5,906 | 35,920,345 | 312 / 365 |
| 2019 | 5,910 | 36,812,859 | 312 / 365 |
| 2020 | 5,927 | 55,827,170 | 312 / 366 |
| 2021 | 5,907 | 53,099,638 | 310 / 365 |

The calendar-day counts include weekends and holidays. The audited gold archive is private under `local/data-cont-002/results/44abfe93-04b1-45c2-988c-42307e33be72` relative to the primary GoldEdge checkout. Use the fixed source manifest `0203fd9cc189f90a53c4dbeafd9565dbf8d77f344ee51576ede75a1ab8819efa`.

## Verified source inventory

The 53,225 staged files contain 382,736,506 records, matching the two run counters after reconciliation by unique instrument and UTC hour. All staged file checksums passed and every staged hour belongs to its frozen schedule. Adding verified BI5, SDK, and audited desktop cache hours gives the following inventory. The source totals count complete UTC hours of ticks before the exact London and Chicago window trims. Exact record duplicates and corrupt records were zero in the audited source data. The review found no crossed or improperly scaled quotes under the frozen broad price bounds.

| Instrument | Verified UTC hours | Frozen source hours | Verified source ticks | Hours without quotes |
|---|---:|---:|---:|---:|
| EURUSD | 7,274 | 7,308 | 38,818,043 | 34 |
| GBPUSD | 7,273 | 7,308 | 38,417,539 | 35 |
| USDJPY | 7,274 | 7,308 | 28,530,846 | 34 |
| US100 | 34,970 | 41,998 | 291,196,962 | 7,028 |
| Total | 56,791 | 63,922 | 396,963,390 | 7,131 |

| Year | EURUSD hours | GBPUSD hours | USDJPY hours | US100 hours |
|---|---:|---:|---:|---:|
| 2015 | 1,038 / 1,044 | 1,038 / 1,044 | 1,038 / 1,044 | 4,419 / 5,981 |
| 2016 | 1,040 / 1,044 | 1,040 / 1,044 | 1,040 / 1,044 | 3,843 / 6,002 |
| 2017 | 1,038 / 1,040 | 1,038 / 1,040 | 1,038 / 1,040 | 3,741 / 5,981 |
| 2018 | 1,038 / 1,044 | 1,038 / 1,044 | 1,038 / 1,044 | 5,249 / 6,003 |
| 2019 | 1,038 / 1,044 | 1,038 / 1,044 | 1,038 / 1,044 | 5,901 / 6,003 |
| 2020 | 1,042 / 1,048 | 1,041 / 1,048 | 1,042 / 1,048 | 5,894 / 6,026 |
| 2021 | 1,040 / 1,044 | 1,040 / 1,044 | 1,040 / 1,044 | 5,923 / 6,002 |

Dated provider notices confirm 24 FX instrument-hours and 205 US100 hours from this inventory. Another 79 FX and 6,823 US100 hours remain unresolved. All 103 missing FX hours align with Christmas or New Year dates. US100 shows an abrupt and sustained onset of evening and overnight ticks on 2018-04-12. Of the unresolved US100 intervals, 6,459 predate that change and 364 are on or after it. The earlier cluster is consistent with a different provider schedule, while the dated notices establish only the individual periods they describe. An acquisition source boundary also occurs in April 2015. The standalone SDK has verified overnight ticks through April 17, then the pending hours from April 19 have desktop empty markers. That boundary alone cannot distinguish a retrieval difference from a schedule change. The April 2018 change is visible within the same desktop export route. Neither this inference nor any documented closure changes the frozen gates. The 58 missing hours without desktop markers are the earlier HTTP 200 empty responses. The known standalone native cache contained no additional valid quotes for the unresolved list. The desktop source has no remaining asynchronous-only empty marker. The private evidence includes each matched interval and provider link in `documented-closures-v2.json`, SHA-256 `5b116f7b2627bf5d0d622482cd14b8f2609b94211dfa9c98765a37bc4dfc0dce`. [Christmas and New Year 2015](https://www.dukascopy.com/swiss/english/about/ournews/market-closures-on-christmas-and-new-year-dbl200430/) · [US Thanksgiving 2015](https://www.dukascopy.com/europe/french/about/ournews/us-thanksgiving-holiday-trading-hours) · [US Memorial Day 2016](https://www.dukascopy.com/swiss/cz/about/ournews/us-memorial-day-holiday-monday-30-may) · [Good Friday 2017](https://www.dukascopy.com/europe/english/about/ournews/easter-weekend-market-closures-dbl200763) · [US Memorial Day 2018](https://www.dukascopy.com/swiss/english/about/ournews/memorial-day-holiday-monday-28-may)

The FX source was complete on 1,816 weekdays. Its timing shortfall is concentrated in fresh and synchronized quotes at 07:00 London, particularly in 2019 and 2021. Among days with complete source, 40 days in 2019 and 48 in 2021 exceeded the 07:00 cross-pair skew limit. This occurred in both London offset regimes. Filling the 11 incomplete-day source units would not resolve the observed timing failures.

Recovery remains limited to the genuinely missing open hours once the dated US100 calendar is resolved. No additional provider request was made for this qualification. The working desktop route requires account access outside this assignment, and the BI5 route remains paused. Do not retry the systematic overnight cluster as if it were proven missing data.

## Frozen gate results

| Year | FX joint ready / all weekdays | EURUSD exit / joint ready | US100 complete / scheduled sessions | US100 fresh minute marks in converted sessions |
|---|---:|---:|---:|---:|
| 2015 | 245 / 261 (93.87%) | 245 / 245 (100.00%) | 68 / 261 | 70.45% |
| 2016 | 254 / 261 (97.32%) | 251 / 254 (98.82%) | 0 / 260 | — |
| 2017 | 247 / 260 (95.00%) | 244 / 247 (98.79%) | 0 / 261 | — |
| 2018 | 236 / 261 (90.42%) | 235 / 236 (99.58%) | 178 / 261 | 93.51% |
| 2019 | 203 / 261 (77.78%) | 199 / 203 (98.03%) | 248 / 261 | 95.65% |
| 2020 | 225 / 262 (85.88%) | 223 / 225 (99.11%) | 244 / 262 | 98.66% |
| 2021 | 193 / 261 (73.95%) | 189 / 193 (97.93%) | 251 / 260 | 98.69% |

The FX panel does not pass the full frozen timing qualification. Aggregate joint readiness is 1,603/1,827 (87.74%) and EURUSD exit availability is 1,586/1,603 (98.94%) on those days. The report enumerates 14 London DST transitions. It retains all weekdays and test failures. Parquet conversion and value round-trip verified 1,816 joint days with 79,541,964 in-window ticks across the three pairs.

| Pair | Fresh at 07:00 | Fresh at 08:00 | Entry proxy available | Exit proxy available | Gaps over 60 s |
|---|---:|---:|---:|---:|---:|
| EURUSD | 1,772 | 1,809 | 1,815 | 1,795 | 53 |
| GBPUSD | 1,758 | 1,807 | 1,814 | 1,800 | 57 |
| USDJPY | 1,733 | 1,781 | 1,809 | 1,736 | 256 |

FX boundary quotes were synchronized on 1,663 weekdays at 07:00 and 1,772 at 08:00 London using the 10-second skew limit. The frozen exit gate uses EURUSD only among joint-ready days. All-day exit counts above are diagnostic.

US100 remains inconclusive under the frozen full-session gate. The current Chicago session clock gives 989/1,826 complete sessions (54.16%). Conversion and value round-trip verified 989 sessions and the qualification read 225,726,454 in-session records. Verified intervals in incomplete sessions remain in the native source inventory. Across converted sessions 890/989 opened with a tick within 10 seconds, and 973/989 had a tick in the last 10 seconds. The US100 annual minute freshness denominator includes only converted sessions.

| Year | US100 ticks in converted sessions | Spread p50 / p95 in points | Gaps over 60 s |
|---|---:|---:|---:|
| 2015 | 4,384,902 | 1.144 / 2.613 | 6,298 |
| 2016 | 0 | — | 0 |
| 2017 | 0 | — | 0 |
| 2018 | 30,633,444 | 1.081 / 3.081 | 1,198 |
| 2019 | 44,144,818 | 1.171 / 3.081 | 731 |
| 2020 | 68,805,509 | 1.562 / 3.540 | 96 |
| 2021 | 77,757,781 | 1.522 / 3.512 | 57 |

Conversion errors recorded for FX and US100 were 0 and 0. The US100 converted series had 0 flagged duplicate rows. Spread percentiles use the existing bounded deterministic reservoir.

### Evidence and eligible inputs

- FX timestamp report SHA-256: `53b2e59683e059865ead62237613259b650f9196385b32caf8e3bf898435f0a2`. Summary SHA-256: `a358a19a613cc4c0bde8afb4e9d80ea0ccf7995b932ddd7944ac73b6266eb88e`.
- US100 technical report SHA-256: `779f696107f29694ce6ca05ef4d0cbcda5e8954f638a89189d8867af976427d5`. Summary SHA-256: `5b8aac52dc877435e5d31ba61c62f31eaf39146df3f2d80752191d23c56f305f`.
- The private run directory is `local/historical-acquisition/qa/desktop-qualification-20261202T211757Z` under the primary checkout. The registry backup and both full evidence inventories are in that directory.
- The synthetic regression suite ran 317 tests, with 316 passed and one skipped.

The approved data scope is the existing XAUUSD discovery archive for the verified New York clock windows described above. A new backtest still requires a matching preregistration, causal implementation, and frozen cost and risk assumptions. US100 and US500 full-session discovery remain unapproved.

The independent Parquet audit verified 6,437 hashes, file sizes and row counts with zero discrepancies. Both registry attempts finished inconclusive. The SQLite backup SHA-256 is `3caceb4244d097601adeba91e32e9e540cdf3e598c3d78074102cba884ae9f51`. The current registry retained every pre-import row. The launch used the initial compatibility patch. The committed regression fix narrows fallback precedence to verified desktop exports and restores a whole-unit precheck. No previously unresolved BI5 hour was replaced in the live audit, and every converted unit had data for all required symbols.
