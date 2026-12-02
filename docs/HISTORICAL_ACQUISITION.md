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

## Standalone JForex SDK acquisition — 2026-12-02

The standalone SDK uses the locally installed JForex 3.6.51 Maven runtime and Java 17. It authenticated to the official demo service in about 4.5–4.9 seconds. The collector uses only `ITesterClient.downloadData` with `ALL_TICKS` on ranges from the existing frozen schedules. It never invokes a strategy. One SDK session handles both workstreams as alternating requests, with a default 4-hour FX window and up to 12 contiguous US100 hours per request. A four-instrument SDK batch reached 75% and timed out after 180 seconds without a verified tick sample. The single-instrument 2-hour US100 sample completed in 19.834 seconds. Sequential requests under one login then completed 12 pending US100 hours in 8.292 seconds (28,148 ticks, 562,960 native bytes) and 4 pending EURUSD hours in 3.676 seconds (24,418 ticks, 488,360 native bytes). The two pending retrieval batches measured 1.34 source hours per second combined, excluding authentication and ingest. This short trial does not establish a provider ceiling. [JForex SDK overview](https://wiki.dukascopy.com/en/development/get-started-api/use-jforex-sdk/download-jforex-sdk/) · [ITesterClient API](https://www.dukascopy.com/client/javadoc3/com/dukascopy/api/system/ITesterClient.html)

The 2015-02-10 08:00 UTC native SDK records matched decompressed BI5 byte for byte for EURUSD (4,758 ticks), GBPUSD (4,860), USDJPY (4,747) and US100 (2,839). This comparison covers timestamp, scaled prices, float32 volumes, tick count and quote ordering. EURUSD and US100 also matched the audited desktop CSVs. No equivalent local desktop CSVs were available for the GBPUSD and USDJPY samples. Store SDK records as `.ticks` with a separate native-format hash and SDK provenance under `jforex-native`. The loader keeps existing BI5 and unresolved BI5 metadata authoritative. Ready units use the existing Parquet conversion and frozen qualification path.

The desktop-cache fallback covered 110 additional pending hours. Native cache bytes and audited desktop CSVs matched in every imported hour. The cache importer recorded 20 EURUSD hours (121,917 ticks) and 90 US100 hours (1,087,138 ticks). Cache matching and writes ran concurrently and finished in about 8.05 seconds after indexing, equivalent to about 13.7 local imports per second. This was a local cache recovery. The import did not complete any new qualification day or session. Original inventories still match 1,588 FX BI5 files, 1,575 US100 BI5 files, 452 Parquet files and the two pause manifests. The old 12 FX and 46 US100 unresolved responses remain in the BI5 ledger.

### SDK controls

Use the reviewed acquisition worktree and the dedicated SDK cache containing the four exact-match 2015 samples. The worker opens the existing registry via its explicit environment path. The launch prompts accept demo credentials with hidden entry, pass them to the SDK through a private pipe, and keep them in process memory for bounded reconnects. A Windows restart needs a new launch and authentication. The verified source checkpoints survive restarts.

```powershell
$env:GOLDEDGE_REGISTRY_DB = 'C:\GoldEdge-historical-acquisition\experiments\registry.sqlite3'
$root = 'C:\GoldEdge\local\historical-acquisition'
$cache = Join-Path $root 'jforex-sdk\sequential-trial'
$python = 'C:\GoldEdge\.venv\Scripts\python.exe'
& $python -m goldedge.jforex_sdk background --data-root $root --cache $cache
& $python -m goldedge.jforex_sdk status --data-root $root
& $python -m goldedge.jforex_sdk pause --data-root $root
```

The live file is `jforex-sdk-live.json` in the data root. It shows the current interval range, request age, retries, last progress, recent verified intervals, ticks and bytes per second, and a rolling estimate based on remaining pending hours. Source bytes are native tick payload bytes. The SDK can also fetch ancillary candle files and use its cache, so the verified payload rate is not a network interface byte rate. Per-workstream event logs and manifests distinguish cache hits from previously uncached payloads. Treat the estimate as provisional until a sustained measurement is available. The process lock fences both acquisition sources. BI5 remains paused.

## BI5 stall diagnosis and recovery checkpoint — 2026-12-02

The original adaptive worker started at 01:46:41 UTC and verified zero new intervals. The event logs identify the failure on both workstreams. The former `www.dukascopy.com/datafeed` endpoint issued HTTP 301 with a `Location` on `http://datafeed.dukascopy.com/datafeed`. The client correctly rejected the HTTPS downgrade, but classified the redirect as a retryable network exception. Across both streams it recorded 66 failures and 61 retries, peaked at one in-flight request, and kept the executor waiting through shared cooldowns. Interval-level progress reporting hid these failed requests until futures completed. Both workers acknowledged a graceful pause, published manifests and released their locks.

The corrected collector starts at `https://datafeed.dukascopy.com/datafeed`. Unexpected redirects stop the shared controller and record the status and destination origin. It closes error responses without waiting to drain their bodies. There is a 10-second per-address connect timeout, a 30-second request deadline for headers and body once connected, and a 3-second idle timeout that bounds the Windows socket wake-up delay. OS DNS resolution is outside the socket watchdog. A separate two-second heartbeat records active interval IDs, elapsed requests, concurrency, 60-second rates, status codes, retries, the last failure, the last successful download and cooldown remaining. Long requests and a prolonged no-progress period are flagged separately from provider waits. Provider cooldowns persist across process restarts. A provider 429 without `Retry-After` triggers a minimum 60-second shared delay with backoff. Both modes observe pauses during request admission and recovery waits.

Live recovery used the existing pending discovery schedule and the previous two-second request cadence with fresh connections. From 02:23:34 to 02:25:29 UTC including checkpointing, the paced run made six GET attempts on the two workstreams, four of which were retries. All six failed before an HTTP response and verified zero intervals. Windows observed a pending TCP connection to `194.8.15.180:443` in `SYN_SENT`. The paced run reduced concurrency from two to one and paused. A separate HTTPS header probe and bounded GET reached a different network address and returned HTTP 429 with no `Retry-After`. The JSON error directed readers to Dukascopy's historical data export guide. The response and direct connection timeout make the same HTTPS route unsuitable for further concurrency trials at this checkpoint. The endpoint remains blocked. No sustained improvement or fastest current method has been established.

The historical baseline was 0.250 verified intervals/s, 5,379 compressed bytes/s and 1,069 ticks/s. It predates the current source behavior. The corrected adaptive mode and paced mode use the same HTTPS destination, so the latter's zero-progress result and the endpoint's 429 blocked an adaptive comparison. The paced mode is the conservative default when access returns. Both workstreams remain paused with the same 3,163 verified BI5 files. A fresh hash and byte check matched all 1,588 FX and 1,575 US100 files and both existing inventory digests below. Final qualification remains pending.

The local Maven cache contains JForex API 2.13.99 and the JForex 3.6.51 runtime. The SDK's `ITesterClient.downloadData` can populate a dedicated cache for a fixed `ALL_TICKS` window without starting a strategy. A live benchmark requires an authenticated demo session and a cache-to-ledger verification pass for the same pending discovery intervals. No configured SDK demo credentials were available in this environment. The earlier XAUUSD collector used desktop `IHistory.getTicks`, full days and an existing JForex cache, so its tick rate cannot be compared directly to verified hourly BI5 throughput. [JForex SDK client](https://wiki.dukascopy.com/en/development/get-started-api/use-jforex-sdk/sdk-client/) · [ITesterClient API](https://www.dukascopy.com/client/javadoc3/com/dukascopy/api/system/ITesterClient.html)

The pause verification checked all 452 Parquet files against their sidecars (390 FX, 62 US100), checked both latest manifest hashes, and ran SQLite `PRAGMA quick_check` on the existing registry. Every hash matched and SQLite reported `ok` with 35 attempt records. The regression command `python -m unittest discover -s tests` ran 314 tests with one skip and no failures.

## Recovery, storage and progress

The headless command runs in a hidden Python process for `start` and `resume`, so JForex and the calling PowerShell window do not need to stay open. Each raw interval is validated before an atomic write and SHA-256 metadata checkpoint. The collector uses thread-local persistent HTTPS connections and a shared adaptive concurrency controller. It starts with one in-flight request, adds one slot per 12 healthy responses, and halves active capacity immediately on retryable overload or transport failures. Concurrency is bounded by the local logical-CPU count and currently available memory (one GiB budget per active tick file); request frequency has no fixed ceiling. The controller honors full `Retry-After` intervals, applies a progressive cooldown when the provider gives no hint, and stops all new requests on HTTP 401/403. HTTP statuses, attempt and retry counts, response latency, verified bytes/ticks, controller capacity, connection reuse, raw decode/validation time, and atomic write time are recorded in event metadata and run manifests. The `all` command shares one controller across the two independent workstreams, with worker counts split across the local hardware limit. Each workstream has a lock, and only pending, hash-unverified intervals are scheduled. State checkpoints refresh every 25 interval outcomes; each completed raw file and its hash metadata are atomically persisted so an interruption can recover even between state checkpoints.

Run these commands from the repository root in PowerShell:

```powershell
.\scripts\historical-acquisition.ps1 -Action start
.\scripts\historical-acquisition.ps1 -Action resume -Mode paced
.\scripts\historical-acquisition.ps1 -Action pause
.\scripts\historical-acquisition.ps1 -Action status
.\scripts\historical-acquisition.ps1 -Action qualify
.\scripts\historical-acquisition.ps1 -Action status -Workstream fx-london
.\scripts\historical-acquisition.ps1 -Action resume -Workstream us100
```

`-Mode paced` is the default. It runs one interval worker per stream and starts requests at least two seconds apart across the whole process. `-Mode adaptive` enables HTTPS connection reuse and adaptive growth after healthy verified intervals. Use it for a live comparison after the direct source is reachable. Read `acquisition-live.json` in the data root for a quick snapshot without scanning the interval inventory. The status command includes this snapshot and marks stale heartbeats.

`-Workstream` accepts `all` (the default), `fx-london`, or `us100`. `start` and `resume` launch hidden processes and return their PID and log paths; `status` reports interval counts, last checkpoint, and adaptive metrics. `pause` writes a cross-process checkpoint request; the collector finishes in-flight interval work, fsyncs event progress and exits without scheduling more requests. `resume` clears that request and uses the existing hashes/manifests. Each interval retries transient responses up to five times. Retry-After is always honored, including values longer than five minutes. If an attempt still pauses on a retryable transport/HTTP failure, the launcher automatically resumes up to five additional rounds with a bounded 60/120/240/300-second recovery backoff, raised when the provider's Retry-After is longer. It stops automatically on explicit access restrictions and non-retryable responses. Unresolved empty/404 payloads remain incomplete and are not assumed to be closures. After a PC restart or exhausted recovery rounds, run `resume` again; verified intervals and checkpoints are reused. Use `-RetryMissing` only after reviewing unresolved empty/404 intervals and the frozen schedule evidence. The output logs and acquired BI5/Parquet data are stored under `C:\GoldEdge\local\historical-acquisition`, outside Git. Existing MARKET-003 retention instructions keep immutable original BI5 files and checksums; raw input is retained alongside verified Parquet rather than deleted.

## Throughput method and benchmark

The measured no-cost headless method is the legacy hourly BI5 HTTPS endpoint, decoded and validated by the existing binary parser and written into the existing Parquet schema. The direct/hourly data already passed exact JForex tick, timestamp, scaled bid/ask and binary32 volume comparisons for seven EURUSD and seven US100 samples; the three GBPUSD and USDJPY histories have no matching local JForex reference. In the matched overlap 2026-12-02 00:48:27–01:27:36 UTC, the old sequential collector verified 587 intervals (12,630,759 compressed bytes; 2,510,332 ticks) and received six empty HTTP 200 responses. Aggregate verified throughput was 5,379 B/s, 1,069 ticks/s, or 0.250 intervals/s. This version used sequential `urlopen()` requests with two-second pacing; it did not persist per-request latency or retry counts, so the exact retry rate cannot be reconstructed. Earlier attempts recorded transient 503 responses and timeouts.

The prior high-throughput XAUUSD collector was a desktop JForex `IHistory.getTicks` loop, not a headless HTTP collector. Its 500 ms configured delay yielded 2,091 saved full-day files from 2,457 requested days in 1,707.7 seconds: 1.44 day requests/s and roughly 171,500 saved ticks/s. It used another instrument, full-day scope, JForex caching and different output/validation. It is not an apples-to-apples speed comparison and cannot replace the frozen FX-window or US100 session plans.

Dukascopy's current [bulk export guide](https://wiki.dukascopy.com/en/development/data-export/) describes a daily BI5 layout in a Requester Pays S3 bucket and recommends S3-specific parallelism/connection-pool settings. No S3 calls were made because that endpoint can incur request and egress charges; those recommendations do not establish limits for the free legacy hourly HTTP route. The public documentation does not publish an applicable hourly-endpoint request-rate, bandwidth or concurrency ceiling. No explicit 401/403 access restriction was observed in the logged runs; transient 503 responses and transport timeouts were. A standalone [JForex SDK](https://wiki.dukascopy.com/en/development/get-started-api/use-jforex-sdk/download-jforex-sdk/) supports historical data through `ITesterClient`/`ALL_TICKS`, but this repo has no ready headless SDK collector and no SDK speed benchmark has been run. The selected adaptive direct method is therefore the fastest measured *existing no-cost headless path*; no claim is made that it beats an authenticated SDK harness or the paid S3 route.

The adaptive configuration has passed synthetic controller, retry-after, connection-reuse, restriction-stop and pause-checkpoint tests, but it has not yet been activated against Dukascopy because the existing legacy process still holds both acquisition locks and has no graceful pause hook or attached console. Record the optimized live throughput, stable concurrency, error/retry rate and competing-method benchmark only after the old process releases the locks. The new manifests time BI5 validation, raw writes, request response latency and Parquet conversion separately. A prior local sample-file microbenchmark decoded/validated representative FX and US100 hours in 5–10 ms, with Zstandard Parquet write/read in approximately 1–5 ms per sample; observed network response cadence, not CPU, disk, or memory, was the old collector's limiter. The 1 Gbit provider-independent line-rate figure supplied by the operator was not approached; the active Ethernet adapter negotiated 2.5 Gbit/s. These system-level observations do not imply Dukascopy would permit line-rate downloads.

Measured sample-based estimates before bulk acquisition:

| Workstream | Expected hourly files | Raw BI5 estimate | Parquet estimate | Total with 15% headroom |
|---|---:|---:|---:|---:|
| FX London | 21,924 | 1.46 GB | 11.02 GB | 14.34 GB |
| US100 | 41,998 | 3.38 GB | 28.52 GB | 36.69 GB |
| Combined | 63,922 | 4.84 GB | 39.54 GB | 50.03 GB |

The estimates apply 2x sample variability headroom for FX, 2.5x for US100, and 40 uncompressed bytes per Parquet tick. There was approximately 518 GB free before bulk collection. The former two-second aggregate request limiter implied about 35.5 hours of request starts before response latency, retries and conversion; it is superseded by the adaptive controller and is not an ETA or a current rate limit. Actual throughput is recorded in each run manifest.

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

At that earlier snapshot, twelve FX and five US100 HTTP 200 empty files remained unverified, not market closures. Prior attempts ended inconclusively after bounded HTTP 503 retries; the verified files were retained. The then-current legacy launcher used per-attempt request pacing and a shared two-second limiter. The adaptive implementation documented above removes that fixed bulk limiter, honors complete `Retry-After` instructions, and stops on explicit access restrictions.

The latest completed FX timing-only report from attempt `6137c597` has SHA-256 `f1cd9f5950815992c659147349ed882a8cb65a2174f13589670fcc3f528f8070`. It is inconclusive on incomplete source coverage: 55/261 joint-ready (21.07%) in 2015 and zero in 2016-2021; EURUSD exit proxy 55/55 among ready days; 1,771/1,827 weekdays missing or incomplete; 14 London DST transitions; >60-second internal gaps were EURUSD 0, GBPUSD 0, USDJPY 1. The 95% annual joint-readiness gate is not a final result yet.

The latest completed US100 report from attempt `b99db350` has SHA-256 `5de43acb16c694a783aa70942bae1447bc576eb880a32466b3f7e0bfe51180dd`. It predates the active source checkpoint and the new aggregation fix. It reports 26/261 complete 2015 sessions (9.96%), none in later years; 1,394,961 Parquet ticks; zero duplicates; 78.74% fresh-minute coverage; and 1,625 gaps over 60 seconds. Partial 2015 spread points: P50 2.170, P90 2.942, P95 4.013, P99 5.324 (min 0.200; max 6.467). The old report's top-level `totals.missing_hour_files` is wrong (0); annual rows and `missing_intervals` show 41,331 missing source-hour files at that earlier checkpoint. The code now counts hours for sessions without Parquet, and a synthetic regression covers this case; the next completed-attempt report must still be inspected before final QA.

At snapshot, FX retained 734 verified BI5 files / 17,711,170 B and 168 Parquet files / 15,847,074 B; its workstream directory used 70,121,312 B. US100 retained 709 verified BI5 files / 9,146,353 B and 26 Parquet files / 11,539,842 B; its directory used 83,475,118 B. The total storage estimate with 15% headroom remains 50.03 GB; 518,116,790,272 B were free at snapshot. Storage is not a blocker. MARKET-003 retention requires keeping validated raw BI5 and checksums beside Parquet, all under `C:\GoldEdge\local\historical-acquisition` and outside Git.

Both streams were in progress at snapshot. The current command is `status`; `resume` now automates bounded retry rounds, and `-Workstream fx-london` / `-Workstream us100` can inspect or resume one stream. The complete 2015-2021 source files are still incomplete. Empty/404 intervals remain unclassified unless supported by schedule/calendar evidence. Full FX annual qualification, full-session US100 QA, empty interval disposition and the 95% FX gate remain open. No direction, return, strategy backtest, optimization, reserved data access or order is permitted. Engineering regression after the latest code changes: 304 passed, one skipped.

## Adaptive implementation handoff — 2026-12-02

The active legacy run is from attempt FX `2ce97660-14bc-497b-a062-23822ab2c600` and US100 `33756bf5-0e15-476f-9a40-67b2703908e8`, using the prior sequential implementation. At the 2026-12-02 01:26 UTC status checkpoint it had 1,428/21,924 FX intervals and 1,444/41,998 US100 intervals verified; 12 FX and 22 US100 empty responses remain unverified. It was still making progress when checked, and both workstream locks were held. The adaptive code has a cross-process `pause` command, but the already-running legacy workers do not poll its pause file and have no attached console. Do not start a second worker while either lock exists. Completed BI5 data and metadata are atomic and hash-checked, so a stopped in-flight request can be retried by `resume`; the interrupted legacy attempt may remain unfinished in SQLite until reconciled.

The active acquisition ledger is `C:\GoldEdge-historical-acquisition\experiments\registry.sqlite3`, with 31 attempts at the time checked. The adaptive code supports the `GOLDEDGE_REGISTRY_DB` environment variable so a process launched from another worktree can append to that existing ledger. Keep that local SQLite file out of Git.

## Throughput activation checkpoint — 2026-12-02

The legacy processes stopped after the attached-console control signal; no forceful process termination was performed. Their completed interval files and SHA-256 metadata remain in place. The optimized worker launched at 01:46:41 UTC using this worktree and the existing registry. It recovered the two stale lock records, owns the FX and US100 locks, and resumes the same pending discovery intervals. Launcher PID 15888 has collector child PID 19120. Use `-Action pause` for a checkpoint before changing code or restarting; use `-Action status` for verified counts.

Immediately before the optimized launch (01:44 UTC), FX had 1,588/21,924 verified source hours (12 empty responses unresolved) and US100 had 1,575/41,998 (46 empty responses unresolved). Verified source totals by instrument were EURUSD 2,749,670 ticks / 14,888,348 B; GBPUSD 2,691,993 / 14,413,183 B; USDJPY 1,990,857 / 10,090,480 B; US100 4,366,161 / 22,030,252 B. Annual source-hour coverage then stood at FX 1,570/3,132 in 2015, 3/3,132 in 2016, 3/3,120 in 2017, 3/3,132 in 2018, 3/3,132 in 2019, 3/3,144 in 2020 and 3/3,132 in 2021; US100 1,569/5,981 in 2015, 1/6,002 in 2016, 1/5,981 in 2017, 1/6,003 in 2018, 1/6,003 in 2019, 1/6,026 in 2020 and 1/6,002 in 2021. These remain incomplete source counts, not qualification results.

The latest live inspection at 02:02:47 UTC showed no new verified interval since launch (16m06s) and no adaptive checkpoint yet; the optimized effective rate, actual steady concurrency, HTTP-error rate and retry rate are therefore unmeasured. The controller starts with one in-flight request, grows by one after each 12 healthy intervals, halves on retryable overload, has no fixed requests-per-second ceiling, and locally caps concurrency at 23 (11 FX / 12 US100 worker threads available). It honors provider `Retry-After` in full and stops on HTTP 401/403. No explicit access restriction was observed; previous legacy runs did record transient 503/timeouts. Controller metrics are persisted in state after 25 interval outcomes and in the final run manifest, so a long provider wait can leave ordinary status counts at the preceding checkpoint.

The measured legacy baseline in the matched overlap was 5,379 compressed B/s, 1,069 ticks/s and 0.250 verified intervals/s. The optimized process has so far verified 0 new bytes in its first 16m06s (no measurable improvement; not a sustainable-rate estimate). At 60,701 pending intervals, the old measured rate implies approximately 64–67 hours, excluding retries, empty/404 disposition and QA; the optimized ETA is unknown. Current private store size is 277,043,246 B total (61,422,263 B BI5; 48,243,300 B Parquet; remaining bytes are manifests, state and logs), with 516,052,705,280 B free on C:. The existing sample-based 50.03 GB full-acquisition estimate remains adequate. All completed raw BI5 files were reread and their SHA-256 and length matched metadata (FX 1,588/1,588, US100 1,575/1,575; zero mismatches). SHA-256 of sorted `interval_id NUL source_sha256 LF` inventory records: FX `9e6c4685d47587a0c7bcee9f1d26ced3692d886d82f72c89bc09aa486294a8b6`; US100 `c52783c7c18526d969fd474208ab7312ae9c06c3535da07ef0a4a9250ff9ed6f`.

The targeted acquisition suite passed 26/26. The full unittest suite passed 309 tests with one skip when rerun with the Windows permissions required by process-tree cleanup, hard-link and junction tests. An unprivileged initial run exposed those three sandbox permission errors; the elevated regression run resolved them. No synthetic test read market data.
