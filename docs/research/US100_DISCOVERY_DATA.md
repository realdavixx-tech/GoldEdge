# US100 Discovery Data Acquisition and Qualification

Updated 2026-12-01 · independent plan `US100-DATA-001` · technical qualification only.

## Scope and separation

This workstream acquires USATECH.IDX/USD bid/ask tick data across full Dukascopy sessions in the 2015–2021 discovery partition. It has its own frozen plan, registry attempt, local directory, report and technical gates; it is not part of the EURUSD London handoff experiment. Do not restrict the data to one session for future strategy research.

The operator confirmed Dukascopy authorization for intended automated historical acquisition and private local archival on 2026-12-01. This is operator-confirmed, not an independent legal opinion. Do not repeat the permission investigation unless a material restriction or conflicting term appears. No subscription or paid source was used. No data beyond 2021 was accessed, no directional feature or strategy return was calculated, and no order was placed. HYP-002 and HYP-004 remain rejected and closed.

## Instrument, schedule and method

The Dukascopy instrument identifier is `USATECH.IDX/USD`; its legacy hourly feed identifier is `USATECHIDXUSD`. The mapping, price divisor 1,000, UTC timestamps, scaled prices, tick counts and volume fields were cross-checked against the local JForex US100 export. One second-Tuesday-in-February sample from each year 2015–2021 matched the JForex sample exactly.

Dukascopy's [published sessions](https://wiki.dukascopy.com/en/manuals/jforex4-desktop/trading-sessions/) list US 100 Tech Index (`USATECH.IDX`) as 17:00–15:15 America/Chicago. The frozen scheduler represents the weekly opens Sunday through Thursday and clips each daily session to that exact local interval using pinned `tzdata==2026.6`; the 15:15–17:00 closure is outside the converted session. The hourly endpoint may include minutes outside the session at its partial-hour edges; Parquet conversion filters these out.

The collector uses the legacy direct hourly BI5 endpoint, not the AWS Requester Pays S3 bucket from the [current export guide](https://wiki.dukascopy.com/en/development/data-export/). The seven sample reports are private at `C:\GoldEdge\local\historical-acquisition\us100\preflight.json`, SHA-256 `7eca986f0b7fb0006ad720aededffcf5adca58ef8e31425f7d7a9a218c13c8a`. Each file hash, source URL, tick count and timestamp range is preserved there.

## Technical qualification

Preflight passed 7/7 yearly samples and 7/7 exact JForex comparisons. BI5 records are parsed as raw LZMA and big-endian `>IIIff` (hour-relative milliseconds, ask integer, bid integer, ask-volume float32, bid-volume float32). The collector checks timestamps within their UTC hour, nondecreasing order, finite nonnegative volume, ask/bid order and a broad 1,000–30,000 index-point sanity range on every tick. Volume values are stored unchanged; Dukascopy documents them in millions of base-currency units. The resulting synthetic Parquet round-trip passed the repository UTC tick schema and exact-value comparison.

Full-run QA checks source and Parquet SHA-256, timestamp integrity, missing intervals, duplicate records and timestamp pairs, bid/ask integrity, price scale, spread distributions, minute quote freshness, within-session gaps, session coverage and annual completeness. Annual P50/P90/P95/P99 spread quantiles use a deterministic Algorithm R reservoir capped at 100,000 quotes per year to bound memory; quote counts and spread extrema remain exact. This sampling detail will be carried into the final QA report.

The schedule generates 41,998 hourly source intervals. Initial attempt `abfcb5f9-fb5b-4281-956f-53833fd04c28` downloaded 98 bulk intervals before being stopped for an error-recording fix; its event log SHA-256 is `00c3fff185198995c9ce4e56518c2f58b9d72c65a2643b54b4ed73687af2c286`. Linked recovery `a36fa3c0-2c29-469a-a7d3-db30a2e28950`, attempt `359c8b54-1d91-4900-af7c-5d0f68cf14a8`, and attempt `b99db350-0d6c-4d93-bd5a-f152dd0f0dcd` ended inconclusively after bounded HTTP 503 retries. Attempt `359c8b54` manifest SHA-256 `084f36f036380f8cd64d777b632f97f8525548a0a64b27608934f41be506ad43`; event-log SHA-256 `13142efb017e89cc0d1cd1dec84905500b2751af6a9b72b66a4e3015ed607cec`. Latest attempt `38037562-17d2-456b-b5c9-ee9aa62f5307` (parent `b99db350`) was active at 2026-12-01 23:43:56 UTC.

At that snapshot, 709/41,998 source-hour files were verified, with 1,734,989 ticks and 9,146,353 source bytes. Five empty responses remain `empty_response_unverified`; none is treated as a closure. Current-attempt throughput was 637,322 B / 127,189 ticks over 174.088 seconds (3,661 B/s; 731 ticks/s). Sorted source-hash aggregate SHA-256 `41b6f2f6d1091b21273b600b09f7ed7a8bde308f5664b2a8ff93e54cc3fd4315`; event-log snapshot SHA-256 `2efc9ec7ac6682be22822788a7781f65961e9c0071f619256b3add778e9395fb`. Private progress snapshot SHA-256 `196bae6fcf87e1daf2b486bfb3e257a98ec701099b3d30fe1e4b3ce2c22a004d`.

Verified US100 source-hour counts by year: 2015 703/5,981; 2016 1/6,002; 2017 1/5,981; 2018 1/6,003; 2019 1/6,003; 2020 1/6,026; 2021 1/6,002. The last completed technical QA report SHA-256 `5de43acb16c694a783aa70942bae1447bc576eb880a32466b3f7e0bfe51180dd` predates the current source checkpoint and the QA fix. It had 26/261 complete sessions in 2015 and zero later, 1,394,961 ticks, zero duplicates, 78.74% fresh-minute coverage, 1,625 gaps above 60 seconds, and partial spread quantiles P50/P90/P95/P99 2.170/2.942/4.013/5.324 points (range 0.200-6.467). Annual rows and `missing_intervals` show 41,331 missing hours at that earlier checkpoint, while the top-level `totals.missing_hour_files` incorrectly reports zero. The aggregation fix and a synthetic regression now pass; verify the next report after the active attempt completes.

The partial technical qualification snapshot at 23:01:23 UTC is stored outside Git at `C:\GoldEdge\local\historical-acquisition\qa\snapshots\partial-qualification-20261201-2301Z.json` (SHA-256 `e9c5a8202b8bfbc27df0f58e67fa68acf8368b8b4f4fedc0eb42a1860d81e32d`). It covered three converted Parquet sessions (1,405,649 B; 174,117 ticks) and saw 397/41,998 source-hour files verified while acquisition continued. Three sessions were complete in 2015 (3/261, 1.15%); 2016�2021 each had zero complete sessions. Across those three files duplicate records were zero, fresh-minute coverage was 81.27%, and 120 gaps exceeded 60 seconds. Partial spread quantiles were 1.693 / 5.484 / 5.935 index points at P50 / P95 / P99 (range 0.200�6.467). The top-level `totals.missing_hour_files` currently omits missing intervals for sessions with no Parquet path; annual rows and `missing_intervals` remain the completeness evidence. Fix and regression-test this aggregation before declaring full US100 QA complete. These partial-session diagnostics do not establish annual completeness.
See the [headless acquisition runbook](../HISTORICAL_ACQUISITION.md) for start, resume and progress commands. Raw BI5 and converted Parquet stay under `C:\GoldEdge\local\historical-acquisition\us100`, outside Git. Technical quality does not establish a profitable strategy, FTMO suitability or deployment approval.


## Throughput activation update - 2026-12-02

At 01:44 UTC, 1,575/41,998 US100 source-hour intervals were verified: 4,366,161 ticks and 22,030,252 compressed BI5 bytes. By year, verified source intervals were 2015 1,569/5,981, 2016 1/6,002, 2017 1/5,981, 2018 1/6,003, 2019 1/6,003, 2020 1/6,026 and 2021 1/6,002. Forty-six empty provider responses remain unverified and are not classified as session closures.

The optimized persistent-HTTPS/AIMD process started at 01:46:41 UTC and owns this independent workstream's lock. At 02:02:47 UTC it had not added a verified interval in 16m06s or emitted a new state checkpoint. Optimized US100 throughput, actual stable concurrency, HTTP-error/retry rate and remaining time therefore remain unmeasured. Full-session collection, all-session QA checks and the 2015-2021 discovery boundary are unchanged. No reserved data or directional strategy result was accessed or calculated.

## Desktop export qualification

See the [discovery qualification report](DISCOVERY_DATA_QUALIFICATION.md) for source reconciliation and session coverage under the frozen calendar. Earlier data show a sustained change in observed overnight coverage starting on 2018-04-12. Preserve the plan denominator while the historical session schedule is reconciled.
