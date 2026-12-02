# FX London Handoff Data Acquisition and Qualification

Updated 2026-12-01 · plan `FX-LONDON-DATA-001` · discovery data only.

## Decision and scope

The operator confirmed Dukascopy authorization for the intended automated historical use and private local archival on 2026-12-01. The automated download is permitted under that operator confirmation; no independent legal opinion is claimed. This supersedes the earlier feasibility report's permission hold. Do not repeat that investigation unless a material restriction or conflicting term appears.

The frozen scope is EURUSD, GBPUSD and USDJPY bid/ask tick timestamps from 2015–2021, Monday–Friday, 06:55–09:35 Europe/London. Keep the 07:00–08:00 observation window and 08:00–09:30 planned trading window. Retain all weekdays in the denominator; the plan has no holiday exclusions. Do not compute a directional feature, any signed price change, strategy return or backtest. HYP-002 and HYP-004 remain rejected and closed. The separate [US100 data workstream](US100_DISCOVERY_DATA.md) remains independent.

## Source and sample verification

The collector uses the legacy hourly direct BI5 endpoint, rather than the AWS S3 Requester Pays bucket described in Dukascopy's [current export guide](https://wiki.dukascopy.com/en/development/data-export/). The guide describes the present daily format; old hourly file timestamps were checked directly rather than assumed equivalent. Across one second-Tuesday-in-February sample in each year 2015–2021:

- 21/21 FX instrument-hours passed parsing, ordered UTC-hour timestamps, quote ordering, finite volumes and broad price-scale checks.
- EURUSD matched the existing JForex export exactly in all seven yearly samples: tick count, each timestamp, scaled bid/ask and both volume fields after binary32 round-trip.
- No local GBPUSD or USDJPY JForex export exists. Their provider feed IDs and 100,000 / 1,000 price divisors were checked against the existing instrument map, the documented FX convention and conservative price bounds. Direct sample equivalence to JForex remains unverified for these two pairs.
- The preflight report, with per-file source hashes and counts, is private at `C:\GoldEdge\local\historical-acquisition\fx-london\preflight.json`; SHA-256 `0c7a0fb58631e838348f39609369a9e987937c17aa458167e181883d9f556b8c`.

Timestamp offsets, ask/bid field order and bid/ask volumes match the legacy decoder used by this collector. JForex CSV volume decimals are promoted doubles; equivalence is checked by packing both sides back to BI5's float32 representation, avoiding a misleading decimal epsilon. The official guide states volume units as millions of base-currency units; the source values are preserved unchanged.

## Qualification and collection

Pinned `tzdata==2026.6` resolves every London date, including British Summer Time transitions. Files are fetched for each intersecting UTC hour and filtered to the exact half-open London interval before daily Parquet conversion. The output uses the existing UTC tick schema and Zstandard compression, then reads each synthetic or acquired file back and verifies equality and hashes.

Timestamp-only readiness uses the latest quote at or before 07:00 and 08:00 London per pair. It reports freshness, cross-pair timestamp skew, missing intervals and first-entry/exit quote availability. The fixed entry proxy is 08:00 plus 250 ms with a five-second service allowance. The fixed exit proxy is 09:30 on the same clock. A year passes the readiness gate only at 95% or greater joint readiness. Among joint-ready days, EURUSD exit availability must remain at least 99%. These are the existing timing gates; no price direction is part of qualification.

Expected collection is 21,924 instrument-hours (7,308 per pair). Earlier linked attempt `af016021-7c55-42bc-9f93-98be0b23021d` ended inconclusively after 333 verified source hours; its manifest SHA-256 is `bb88059ba6670d3d01b0e2c4957fe3034fc8c230af880deb6a4d882a6919f16b` and event SHA-256 `69e9e2a5cd9aef45efb1d48bc8dd2e05646ff691a5f23ea8dd074da24e500965`. Attempts `2f6736aa-c83b-4a00-ba59-9b680356e39d` and `6137c597-4bea-4ced-8d27-325d066c2314` ended inconclusively on bounded HTTP 503 retries. Latest attempt `9a007e26-6111-4d87-8b03-ea9e057b70b5` (parent `6137c597`) was active at the 23:43 UTC snapshot.

At 2026-12-01 23:43:56 UTC, 734/21,924 source-hour files were verified: EURUSD 246 / 1,168,944 ticks / 6,456,769 B; GBPUSD 246 / 1,162,446 / 6,405,599 B; USDJPY 242 / 954,857 / 4,848,802 B. Twelve empty HTTP responses (four per pair on 2015-01-01) remain `empty_response_unverified`, not closures. Current attempt throughput through capture: 1,273,498 B / 231,884 ticks in 173.995 seconds (7,319 B/s; 1,333 ticks/s). Sorted source-hash aggregate SHA-256 `578fcd8af28a8fb71b6bf71dc673755d8622df36a25dd8d3ace2034935cb90f8`; event-log snapshot SHA-256 `8e342c582689e2f2efc381ddd0b4c9f0068b3884ca28c543cb83de975c542152`. These hashes change as files/events append. Private progress snapshot SHA-256 `196bae6fcf87e1daf2b486bfb3e257a98ec701099b3d30fe1e4b3ce2c22a004d`.

Verified FX source hours by year, all three instruments combined: 2015 716/3,132; 2016 3/3,132; 2017 3/3,120; 2018 3/3,132; 2019 3/3,132; 2020 3/3,144; 2021 3/3,132. The latest completed timestamp-only report (SHA-256 `f1cd9f5950815992c659147349ed882a8cb65a2174f13589670fcc3f528f8070`) is inconclusive: 55/261 ready (21.07%) in 2015, zero in later years; EURUSD exit proxy 55/55 among ready days; 1,771/1,827 weekdays missing/incomplete; 14 DST transitions enumerated and >60-second gaps EURUSD 0, GBPUSD 0, USDJPY 1. The report predates current source progress; the final 95% gate is pending.

A partial timestamp-only QA snapshot at 23:01:23 UTC is stored outside Git at `C:\GoldEdge\local\historical-acquisition\qa\snapshots\partial-qualification-20261201-2301Z.json` (SHA-256 `e9c5a8202b8bfbc27df0f58e67fa68acf8368b8b4f4fedc0eb42a1860d81e32d`). It covered 78 converted files (7,576,282 B; 1,039,723 ticks) and marked 1,801/1,827 weekdays incomplete. Joint readiness was 25/261 (9.58%) for 2015 and zero for 2016 through 2021; EURUSD exit availability was 25/25 among the 2015 joint-ready days. Fourteen London DST transitions were enumerated. No gaps over 60 seconds appeared in the available files. This is inconclusive partial coverage, not a final annual gate result; the 95% joint-readiness and 99% exit-availability gates remain pending.

## Throughput and handoff update — 2026-12-02

At the 01:26 UTC status checkpoint, 1,428/21,924 FX intervals were verified; 12 empty HTTP responses remained unverified. In the matched old-collector window 01:01:49–01:31:49 UTC, FX verified 241 intervals, 6,410,263 compressed bytes and 1,265,197 ticks (3,561 B/s; 703 ticks/s). This was sequential `urlopen()` with the former shared two-second limiter. The old code did not retain per-request latency or retry counts. The adaptive implementation in PR #83 adds persistent HTTPS connections, verified-response AIMD concurrency, retry/error telemetry and bounded worker pools; synthetic tests pass, but it has not started because the legacy worker still holds the FX lock. Its stop-file control applies only to workers started with the new implementation. The FX plan, London window, DST rules, annual denominators and 95%/99% qualification gates are unchanged. No direction, return or backtest was calculated.
## Throughput activation update — 2026-12-02

The legacy collector stopped at the 01:44 UTC checkpoint with 1,588/21,924 verified FX hours and 12 unverified empty responses. Verified totals: EURUSD 530 hours / 2,749,670 ticks / 14,888,348 B; GBPUSD 530 / 2,691,993 / 14,413,183 B; USDJPY 528 / 1,990,857 / 10,090,480 B. By year, all three pairs together: 2015 1,570/3,132, 2016 3/3,132, 2017 3/3,120, 2018 3/3,132, 2019 3/3,132, 2020 3/3,144, 2021 3/3,132. Empty source responses remain unresolved, not market closures.

The optimized persistent-HTTPS/AIMD process started at 01:46:41 UTC and owns this workstream's lock. At 02:02:47 UTC it had not added a verified interval in 16m06s or emitted a new state checkpoint, so no optimized FX throughput, request frequency, stable concurrency or retry rate is established. The prior measured aggregate legacy overlap remains 5,379 compressed B/s, 1,069 ticks/s, 0.250 intervals/s. The 95% annual joint readiness and 99% EURUSD exit availability gates remain pending. The 07:00–08:00 observation window, 08:00–09:30 planned trading window, DST handling and denominator are unchanged; no directional feature or strategy return was calculated.

## Remaining limits

The local Dukascopy event timestamp is not local receipt time and cannot prove live cross-pair arrival order or FTMO execution quality. Coverage does not establish a predictive relation, profitability, funded-account suitability or deployment approval. Any unresolved 404 or incomplete interval remains visible and fails readiness; no missing weekday is silently removed.

See [headless acquisition runbook](../HISTORICAL_ACQUISITION.md), [prior feasibility review](EURUSD_LONDON_HANDOFF_FEASIBILITY.md), and the [next-session checkpoint](../NEXT_SESSION.md).

## Desktop export qualification

The standalone SDK and desktop collector later established exact binary sample equivalence for all three pairs. The offline import and frozen timing decision are recorded in the [discovery qualification report](DISCOVERY_DATA_QUALIFICATION.md).
