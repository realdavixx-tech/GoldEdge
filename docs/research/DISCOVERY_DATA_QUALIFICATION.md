# Discovery data qualification

This report covers the 2015–2021 discovery partition. It records source integrity and whether the data meet the frozen timing or session requirements for their intended use. The operator confirmed Dukascopy authorization for private local historical research on 2026-12-01.

## Desktop export import

The desktop staging tree contained 53,225 binary exports and the same number of SHA-256 sidecars. It contained 7,073 distinct empty hours, all with synchronous retrieval markers. The two operational counters reconcile to the binary path count. Source keys are instrument and UTC hour and are reconciled independently against the frozen schedules, BI5 and SDK artifacts. A staging checksum establishes file integrity. The four exact desktop proof samples and any overlapping verified records establish format and source agreement. Desktop exports have their own provenance label.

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

For a new preregistered discovery experiment with matching clocks, the verified XAUUSD archive is usable within the historical windows whose timing gates already passed. HYP-COV-002 verified 5,377 of 5,481 NY morning slots, all with timely exit proxies among ready slots. ORB-COV-001 verified 1,800 of 1,827 days for its frozen morning range and noon exit clock. Both met all seven annual timing gates. General full-session suitability remains inconclusive and HYP-002/HYP-004 remain rejected and closed. [HYP-COV-002](../HYP_002_DESIGN.md) · [ORB-COV-001](ORB_COV_001.md)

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
