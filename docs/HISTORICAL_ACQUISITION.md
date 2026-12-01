# Headless Historical Data Acquisition

Updated 2026-12-02. This runbook covers the private discovery-only acquisition jobs and the headless collector. Detailed workstream findings are tracked separately for [EURUSD London handoff](research/FX_LONDON_HANDOFF_DATA.md) and [US100](research/US100_DISCOVERY_DATA.md).

## Authorization and boundaries

The operator confirmed on 2026-12-01 that Dukascopy authorized the intended historical data use, including automated retrieval and private local archival. Treat this as operator-confirmed authorization, not an independent legal opinion. Do not repeat the permission investigation unless a material restriction or conflicting term appears. No subscription or paid data service is used.

The frozen plans `FX-LONDON-DATA-001` and `US100-DATA-001` restrict collection to the 2015–2021 discovery partition. The 2022–2023 walk-forward, 2024–2026 sealed evaluation, and 2027+ reserve partitions remain untouched. HYP-002 and HYP-004 remain rejected and closed. This work computes no directional feature, return, strategy backtest, parameter search, or order.

## Acquisition method and provenance

The collector uses Dukascopy's legacy hourly HTTP endpoint:

```text
https://www.dukascopy.com/datafeed/{feed}/{year}/{month-1:02}/{day:02}/{hour:02}h_ticks.bi5
```

Feed identifiers are EURUSD, GBPUSD, USDJPY, and USATECHIDXUSD for the research instrument USATECH.IDX/USD. The official [historical export guide](https://wiki.dukascopy.com/en/development/data-export/) describes the current daily BI5 layout and AWS S3 Requester Pays route. No S3 requests were made. The acquisition uses the legacy hourly endpoint, whose timestamp origin was checked directly against JForex for all seven sampled years; the current daily-file guide alone is not being treated as proof of legacy-hourly equivalence.

Each legacy file is raw LZMA. Decompressed records are 20-byte big-endian `>IIIff`: millisecond offset within the UTC hour, ask integer, bid integer, ask volume float32, bid volume float32. The price divisors are 100,000 for EURUSD/GBPUSD, 1,000 for USDJPY, and 1,000 for US100. Broad instrument-specific price bounds are enforced on every decoded tick. Dukascopy documents the volume fields in millions of base-currency units; the values are retained without conversion. Existing JForex comparisons matched each tick's timestamps, scaled bid/ask and bid/ask volumes after binary32 round-trip.

The initial equivalence check used one second Tuesday in February per year, 2015–2021. All 21 FX files and all 7 US100 files decompressed and passed record, timestamp, quote, volume and price-scale checks. EURUSD matched the seven corresponding JForex samples exactly by tick count, timestamp, scaled bid/ask and binary32 bid/ask volume. US100 had the same 7/7 exact sample result. No local JForex GBPUSD or USDJPY export was available; their feed identifiers, record format and broad price scales passed preflight, but direct JForex equivalence is not claimed for those two instruments.

The local preflight reports are kept outside Git at `C:\GoldEdge\local\historical-acquisition\{fx-london,us100}\preflight.json`. SHA-256: FX `0c7a0fb58631e838348f39609369a9e987937c17aa458167e181883d9f556b8c`; US100 `7eca986f0b7fb0006ad720aededffcf5adca58ef8e31425f7d7a9a218c13c8a`. Each report retains per-sample source URL, byte count, tick count and source-file SHA-256.

## Workstreams

### FX London handoff

Collect EURUSD, GBPUSD and USDJPY on every Monday–Friday from 06:55 to 09:35 Europe/London, resolving each date with pinned IANA `tzdata==2026.6`. The UTC hour files are filtered to the exact local collection interval when converted. Preserve the observation window 07:00–08:00 and planned trading window 08:00–09:30 London. The timing-only qualifier checks the two boundary quotes, quote age, cross-instrument synchronization, missing intervals and entry/exit availability. Every eligible weekday remains in the annual denominator. The readiness gate remains at least 95% joint readiness in every year; the existing exit-proxy gate remains 99% among joint-ready days. No price signs are computed.

Expected collection is 21,924 instrument-hours (7,308 per pair). The frozen plan has no weekday holiday exclusions. Any unresolved missing file or incomplete quote interval remains visible and reduces readiness.

### US100

Acquire the USATECH.IDX/USD feed for every session scheduled by the published Dukascopy America/Chicago session clock, over the complete session rather than a selected research window. The feed mapping and 1,000 divisor were cross-checked against the local JForex US100 export. Qualification is independent of the FX workstream and covers timestamp order, file and Parquet hashes, duplicates, bid/ask integrity, broad price scaling, spreads, minute quote freshness, within-session gaps, session coverage and annual completeness. Spread quantiles use a deterministic bounded reservoir of at most 100,000 quotes per year; totals, minima and maxima are exact, and the report labels sampled quantiles.

The schedule generates 41,998 hourly source intervals. A provider 404 is recorded as `not_found_unverified`, not assumed to be a market closure. It remains incomplete until independently supported by the frozen schedule/calendar evidence; exhausted network errors and malformed files also remain distinct incomplete states.

## Recovery, storage and progress

The headless command below runs in a hidden Python process for `start` and `resume`, so JForex and the calling PowerShell window do not need to stay open. Each raw interval is validated before an atomic write and SHA-256 metadata checkpoint. The collector uses bounded retries with exponential backoff and honors `Retry-After`; access restrictions pause network work. The `all` launcher runs at most one worker per workstream with a shared one-request-every-two-seconds start limiter; each worker also spaces its own starts by two seconds. A single workstream may be resumed separately while the other is active, with a two-second per-stream gap and at most one process per workstream. Event logs append interval outcomes, while state checkpoints refresh every 25 intervals. A restart reuses hash-verified completed intervals and the same frozen workstream plan.

Run these commands from the repository root in PowerShell:

```powershell
.\scripts\historical-acquisition.ps1 -Action start
.\scripts\historical-acquisition.ps1 -Action resume
.\scripts\historical-acquisition.ps1 -Action status
.\scripts\historical-acquisition.ps1 -Action qualify
.\scripts\historical-acquisition.ps1 -Action status -Workstream fx-london
.\scripts\historical-acquisition.ps1 -Action resume -Workstream us100
```

`-Workstream` accepts `all` (the default), `fx-london`, or `us100`. `start` and `resume` launch hidden processes and return their PID and log paths; `status` reports interval counts and state. Each attempt retries transient responses up to five times with exponential backoff and honors `Retry-After`. When a retryable transport/HTTP failure still pauses an attempt, the launcher automatically resumes up to five additional rounds, waiting 60, 120, 240, then at most 300 seconds between rounds while retaining the shared request limiter. It stops automatically on access restrictions, non-retryable errors, long `Retry-After` instructions, unresolved empty/404 payloads, or after the configured resume rounds. After a PC restart or an exhausted resume limit, run `resume` again; verified intervals and checkpoints are reused. Use `-RetryMissing` only after reviewing unresolved empty/404 intervals and the frozen schedule evidence. The output logs and acquired BI5/Parquet data are stored under `C:\GoldEdge\local\historical-acquisition`, outside Git. Existing MARKET-003 retention instructions keep immutable original BI5 files and checksums; raw input is retained alongside verified Parquet rather than deleted.

Measured sample-based estimates before bulk acquisition:

| Workstream | Expected hourly files | Raw BI5 estimate | Parquet estimate | Total with 15% headroom |
|---|---:|---:|---:|---:|
| FX London | 21,924 | 1.46 GB | 11.02 GB | 14.34 GB |
| US100 | 41,998 | 3.38 GB | 28.52 GB | 36.69 GB |
| Combined | 63,922 | 4.84 GB | 39.54 GB | 50.03 GB |

The estimates apply 2x sample variability headroom for FX, 2.5x for US100, and 40 uncompressed bytes per Parquet tick. There was approximately 518 GB free before bulk collection. At the configured maximum of one aggregate request start every two seconds, the request schedule alone is about 35.5 hours before response latency, retries and conversion; this is a rate-limit calculation, not a measured completion-time promise. Actual throughput is recorded in each run manifest.

## Current state and blockers

The latest private progress snapshot is `C:\GoldEdge\local\historical-acquisition\qa\snapshots\acquisition-progress-20261201-2343Z.json`, captured at 2026-12-01 23:43:56 UTC / 2026-12-02 00:43:56 Europe/Berlin. SHA-256 `196bae6fcf87e1daf2b486bfb3e257a98ec701099b3d30fe1e4b3ce2c22a004d`. It records hash-verified completed intervals while both workers were active; the full snapshot and all market files remain outside Git.

FX attempt `9a007e26-6111-4d87-8b03-ea9e057b70b5` (parent `6137c597-4bea-4ced-8d27-325d066c2314`) had 734/21,924 intervals verified (3.35%), 3,286,247 ticks and 17,711,170 source bytes. Per instrument: EURUSD 246 files / 1,168,944 ticks / 6,456,769 B; GBPUSD 246 / 1,162,446 / 6,405,599 B; USDJPY 242 / 954,857 / 4,848,802 B. Current-attempt throughput was 1,273,498 B / 231,884 ticks over 173.995 seconds (7,319 B/s; 1,333 ticks/s). Source-hash aggregate SHA-256 `578fcd8af28a8fb71b6bf71dc673755d8622df36a25dd8d3ace2034935cb90f8`; event-log snapshot SHA-256 `8e342c582689e2f2efc381ddd0b4c9f0068b3884ca28c543cb83de975c542152`.

US100 attempt `38037562-17d2-456b-b5c9-ee9aa62f5307` (parent `b99db350-0d6c-4d93-bd5a-f152dd0f0dcd`) had 709/41,998 intervals verified (1.69%), 1,734,989 ticks and 9,146,353 source bytes. Current-attempt throughput was 637,322 B / 127,189 ticks over 174.088 seconds (3,661 B/s; 731 ticks/s). Source-hash aggregate SHA-256 `41b6f2f6d1091b21273b600b09f7ed7a8bde308f5664b2a8ff93e54cc3fd4315`; event-log snapshot SHA-256 `2efc9ec7ac6682be22822788a7781f65961e9c0071f619256b3add778e9395fb`.

Verified source-hour counts by calendar year at that snapshot:

| Year | FX verified / expected hours, all three pairs | US100 verified / expected hours |
|---|---:|---:|
| 2015 | 716 / 3,132 | 703 / 5,981 |
| 2016 | 3 / 3,132 | 1 / 6,002 |
| 2017 | 3 / 3,120 | 1 / 5,981 |
| 2018 | 3 / 3,132 | 1 / 6,003 |
| 2019 | 3 / 3,132 | 1 / 6,003 |
| 2020 | 3 / 3,144 | 1 / 6,026 |
| 2021 | 3 / 3,132 | 1 / 6,002 |

Twelve FX HTTP 200 empty files (four each for EURUSD, GBPUSD and USDJPY on 2015-01-01) and five US100 empty files (2015-01-01 23:00 UTC and 2015-01-19 18:00-21:00 UTC) remain unverified, not market closures. Prior attempts ended inconclusively after bounded HTTP 503 retries; the verified files were retained. The current launcher now adds up to five bounded resume rounds with backoff for retryable transient failures, honors `Retry-After`, and stops on restrictions, non-retryable errors, long wait instructions or unresolved empty/404 responses. Per-attempt request pacing and the shared two-second limiter remain in place.

The latest completed FX timing-only report from attempt `6137c597` has SHA-256 `f1cd9f5950815992c659147349ed882a8cb65a2174f13589670fcc3f528f8070`. It is inconclusive on incomplete source coverage: 55/261 joint-ready (21.07%) in 2015 and zero in 2016-2021; EURUSD exit proxy 55/55 among ready days; 1,771/1,827 weekdays missing or incomplete; 14 London DST transitions; >60-second internal gaps were EURUSD 0, GBPUSD 0, USDJPY 1. The 95% annual joint-readiness gate is not a final result yet.

The latest completed US100 report from attempt `b99db350` has SHA-256 `5de43acb16c694a783aa70942bae1447bc576eb880a32466b3f7e0bfe51180dd`. It predates the active source checkpoint and the new aggregation fix. It reports 26/261 complete 2015 sessions (9.96%), none in later years; 1,394,961 Parquet ticks; zero duplicates; 78.74% fresh-minute coverage; and 1,625 gaps over 60 seconds. Partial 2015 spread points: P50 2.170, P90 2.942, P95 4.013, P99 5.324 (min 0.200; max 6.467). The old report's top-level `totals.missing_hour_files` is wrong (0); annual rows and `missing_intervals` show 41,331 missing source-hour files at that earlier checkpoint. The code now counts hours for sessions without Parquet, and a synthetic regression covers this case; the next completed-attempt report must still be inspected before final QA.

At snapshot, FX retained 734 verified BI5 files / 17,711,170 B and 168 Parquet files / 15,847,074 B; its workstream directory used 70,121,312 B. US100 retained 709 verified BI5 files / 9,146,353 B and 26 Parquet files / 11,539,842 B; its directory used 83,475,118 B. The total storage estimate with 15% headroom remains 50.03 GB; 518,116,790,272 B were free at snapshot. Storage is not a blocker. MARKET-003 retention requires keeping validated raw BI5 and checksums beside Parquet, all under `C:\GoldEdge\local\historical-acquisition` and outside Git.

Both streams were in progress at snapshot. The current command is `status`; `resume` now automates bounded retry rounds, and `-Workstream fx-london` / `-Workstream us100` can inspect or resume one stream. The complete 2015-2021 source files are still incomplete. Empty/404 intervals remain unclassified unless supported by schedule/calendar evidence. Full FX annual qualification, full-session US100 QA, empty interval disposition and the 95% FX gate remain open. No direction, return, strategy backtest, optimization, reserved data access or order is permitted. Engineering regression after the latest code changes: 304 passed, one skipped.
