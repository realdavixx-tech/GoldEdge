# GoldEdge next-session checkpoint | 2026-12-02
This replaces the earlier archive-stage handoff; Git history and RESEARCH_JOURNAL.md retain prior states.

## Active checkpoint - headless historical acquisition | 2026-12-02

The operator confirmed Dukascopy authorization for intended automated retrieval and private local archival; do not repeat permission investigation absent a material restriction or conflict. Frozen 2015-2021 discovery-only plans remain separate for FX-LONDON-DATA-001 and US100-DATA-001. The final legacy snapshot at 2026-12-02 01:44 UTC recorded 1,588/21,924 verified FX source hours and 1,575/41,998 US100 source hours. Twelve FX and 46 US100 empty HTTP responses remain unverified, not closures. Per-instrument verified ticks: EURUSD 2,749,670; GBPUSD 2,691,993; USDJPY 1,990,857; US100 4,366,161. The matched legacy overlap measured 5,379 compressed B/s, 1,069 ticks/s and 0.250 verified intervals/s; legacy per-request retry counts were not instrumented.

Partial timing-only FX QA from 23:40 UTC reports 55/261 ready (21.07%) for 2015, zero for 2016-2021, and 55/55 same-day exit proxies among ready days; this is inconclusive on incomplete source. Fourteen DST transitions were enumerated. The partial US100 report has 26/261 complete sessions in 2015, zero in later years, 1,394,961 ticks, zero duplicates, 78.74% fresh-minute coverage and 1,625 gaps over 60 seconds. Its saved top-level missing-hour total is stale (zero reported vs 41,331 missing in detailed rows); the aggregation fix now passes a synthetic regression, and the next completed report must confirm it. Full 95% annual FX readiness and US100 annual integrity remain pending.

The legacy collector used sequential `urlopen()` requests and a shared two-second limiter; earlier runs recorded HTTP 503 responses and timeouts. The optimized direct implementation with persistent HTTPS and AIMD was activated at 01:46:41 UTC in the existing data root, using the active SQLite ledger. At 02:02:47 UTC it owned both workstream locks but had produced no new verified interval in 16m06s; optimized throughput, stable concurrency and live retry rate are not yet established. It starts at concurrency 1, adds a slot per 12 healthy responses and halves on overload; worker pools are split 11/12 under a 23-worker local CPU/memory cap. It has no fixed requests-per-second ceiling, honors full Retry-After values and stops on HTTP 401/403. The current guide documents only a Requester Pays S3 bulk route and its S3-specific parallelism recommendations; it publishes no applicable ceiling for the legacy hourly endpoint. S3 was not accessed or purchased. A standalone JForex SDK is officially usable without the desktop client but still has no ready local collector or measured benchmark. The targeted acquisition suite passed 26 tests. Full regression passed 309 tests with one skip when rerun with the Windows permissions required by process-tree, hard-link and junction tests.

Partial timing-only FX QA reports 55/261 ready (21.07%) for 2015, zero in 2016-2021, and 55/55 same-day exit proxies among ready days; this is inconclusive on incomplete source. Fourteen DST transitions were enumerated. The partial US100 report has 26/261 complete sessions in 2015, zero in later years, 1,394,961 ticks, zero duplicates, 78.74% fresh-minute coverage and 1,625 gaps over 60 seconds. Its saved top-level missing-hour total is stale (zero reported vs 41,331 missing in detailed rows); the aggregation fix now passes a synthetic regression, and the next completed report must confirm it. Full 95% annual FX readiness and US100 annual integrity remain pending.

Run `scripts/historical-acquisition.ps1 -Action status` for counts, and add `-Workstream fx-london` or `-Workstream us100` to inspect one stream. `-Action pause` is supported by the active optimized process; `resume` clears the pause file and continues hash-verified pending intervals. Its current PIDs are 15888 (launcher) and 19120 (collector); do not start a second worker while either lock exists. The active local ledger is `C:\GoldEdge-historical-acquisition\experiments\registry.sqlite3`; when launching the worktree, set `GOLDEDGE_REGISTRY_DB` to this path. The current controller metrics are checkpointed after 25 interval outcomes, so a long provider Retry-After can leave `status` displaying the preceding interval count until a request finishes. Estimated remaining time at the old 0.250–0.262 verified intervals/s baseline is roughly 64–67 hours for 60,701 pending intervals, excluding unresolved empties, retries and QA; optimized ETA is unknown. The 2015-2021 source remains incomplete. Do not classify 404/empty as closures without schedule evidence. No direction, return, backtest, reserved access or order; preserve all later partitions. See [runbook](HISTORICAL_ACQUISITION.md), [FX record](research/FX_LONDON_HANDOFF_DATA.md), and [US100 record](research/US100_DISCOVERY_DATA.md).

## Historical research checkpoint — accessible-data feasibility (superseded)

The earlier feasibility review deferred acquisition pending source-use clarification and coverage. The operator's 2026-12-01 authorization confirmation supersedes the acquisition hold. Headless collection is now active under a separate data-only plan; annual timing qualification and FTMO cost/power gates remain open. This task performs no directional evaluation. HYP-002 and HYP-004 remain closed. M09 supports costs/volatility; keep the opening-auction and M03 designs deferred. [Feasibility audit](research/EURUSD_LONDON_HANDOFF_FEASIBILITY.md) · [FX acquisition checkpoint](research/FX_LONDON_HANDOFF_DATA.md) · [Original candidate proposal](research/ACCESSIBLE_DATA_STRATEGY_DISCOVERY.md#first-feasibility-proposal-eurusd-london-handoff) · [Opening-auction blockers](research/OPENING_AUCTION_FEASIBILITY_AUDIT.md)

## Historical archive-stage resume sequence (superseded)
1. Check local test count and verify saved smoke report hash; do not rerun successful smoke solely for documentation. Review registry metadata, preserve private archives and backups.
2. Implement bounded-memory event/equity recording and explicit chronological cross-day state in synthetic tests. Avoid per-tick unbounded lists. Preserve unresolved exposure, abstentions and missingness.
3. Freeze intended strategy session/horizon, entry/exit/gap/stop policy, missingness eligibility, costs and risk assumptions; no hindsight filtering, no broker-calibrated claims. Preregister HYP-001 with baseline, effect hurdle and variant family before any historical strategy P&L. High reasoning for research design.
4. Only then discovery-only strategy replay and inference; no reserved data until frozen validation recipe. Broker calibration still outstanding (BROKER-PILOT-001 Jan 4 2027 15–16 UTC). No paid challenge or real orders.

The fixed partitions remain 2015–2021 discovery, 2022–2023 walk-forward, 2024–2026 final sealed evaluation after year-end, and 2027+ reserve/prospective only after freeze. Local reserved prices remain untouched; incidental public aggregate exposure is documented in LIT-001. The 2026-12-01 authorization confirmation covers the intended automated acquisition and private archive; broader deployment rights remain unknown. The acquisition background workers are active as recorded in the current checkpoint above.

### Latest checkpoint
Operator reports PR36 done and Stage D saved report hash matches. E1 bounded account recording implemented on pending PR; run full regression suite after merge. Remaining: bounded decision output and cross-day historical orchestration, then freeze HYP-001 before directional replay. No need to rerun flat integration solely for documentation.

### E2 checkpoint
E1 operator-confirmed 116 tests OK. E2 continuous replay implementation pending verification; run full regression suite (expected 122) and fixed 28-day flat-only CLI goldedge.continuous_replay --confirm-authorized. Expect 8064 decisions, zero orders, unchanged equity. Verify report and files. Then High reasoning for HYP-001 coverage/cost/risk and hypothesis preregistration; no directional historical P&L before freeze.

### Current checkpoint — E2 flat pass
Operator reports E2 continuous_flat_pass, 1801550 ticks, 8064 decisions, 27266 equity buckets, zero orders, 3.7036426s. Report and checksums in docs/BT_001.md. Verify report/artifact hashes and provide regression summary (122 expected); do not rerun successful smoke for documentation. Next High reasoning: consult master knowledge, review economic mechanism and counterevidence, freeze HYP-001 intended-use coverage, strategy, execution and inference before directional P&L. No reserved access, no new acquisition or live orders. Broker calibration outstanding.

### HYP-001 design checkpoint
See docs/HYP_001_DESIGN.md and experiments/hyp-cov-001.json. Proposed conditional reversal only, not frozen HYP-001. Register HYP-COV-001 before implementing/running the timing-only diagnostic; no strategy returns. Verify E2 artifact hashes and regression count. If coverage gate passes, review residual gaps and freeze complete directional hypothesis, cost stress, risk, baseline and inference before P&L. If inconclusive, preserve result and redesign prospectively or remediate. No reserved access.

### HYP-COV-001 implementation checkpoint
Operator reports plan registered. Run full regression suite (129 expected), then python -m goldedge.hyp_cov --confirm-authorized. Preserve all yearly gate results and dated slot records; no tuning coverage after outcomes or directional evaluation. See docs/HYP_001_DESIGN.md.

### Current checkpoint — HYP-COV-001 inconclusive
Attempt 76974c53-1741-4e0b-a82b-6e412aab430e completed diagnostic but failed fixed annual gates in 2015, 2018, 2019. See docs/HYP_001_DESIGN.md for exact metrics and hashes. HYP-001 P&L blocked. Verify report and slots hashes and inspect existing timestamp-only failure inventory by date and clock, without changing the original thresholds or deleting years. No new quote processing needed for this review. Document confirmed provider closures separately; any changed design requires new registered plan. No reserved access.

### Failure review checkpoint
No-prior slots cluster entirely on holiday-associated dates; partial provider confirmation only. Original gate unchanged; HYP-001 blocked. Run full regression suite (132 expected) and python -m goldedge.hyp_cov_review --confirm-authorized. This is retrospective timing-only review of original 250 missing exits with parent hash binding; no new eligibility threshold, no directional outcomes. Review delay distribution before proposing any new preregistered design.

### Latest checkpoint — delayed exit review completed
Original HYP-COV-001 report/slots/ledger hash binding passed per operator output; 250 delayed exit proxies all later same day, max 39.61s, 247 within 30s. HYP-001 remains blocked. See docs/HYP_002_DESIGN.md and experiments/hyp-cov-002.json for distinct half-hour timing-only preregistration. Register exact plan first, then implement/run timing diagnostic; no P&L or reserved data. No repeated original review needed. If new gate fails, pause rather than parameter-search until pass. Exact test count and saved review report hash independently unverified remotely.

### HYP-COV-002 implementation checkpoint
Operator reports plan registered. After PR merge run regression suite (138 expected), then python -m goldedge.hyp_cov002 --confirm-authorized. Expect 5481 potential slots per freshness setting across all seven years, 299464400 timestamps, annual gate and separate late-exit counts. No directional outcomes or reserved access. If all years pass, review limitations then freeze HYP-002 before directional replay; if any fail, stop redesign cycle and review data/remediation or alternate architecture. No retroactive revision of HYP-COV-001.

### Current checkpoint — HYP-COV-002 passed
All seven annual timing gates passed per operator, 5377/5481 ready, 100% exit proxies, 21 long-gap flags. See docs/HYP_002_DESIGN.md for report/slots SHA and limitations. HYP-002 directional research probe preregistration file prepared (primary fade, one continuation variant, matched-long/flat/placebo). Register experiments/hyp-002.json before implementing or evaluating returns. Verify local timing artifacts/registry and regression count. Implement exact synthetic-tested strategy replay, fixed cost scenarios, daily paired summaries and inference; no price outcomes until code/plan freeze. Keep all discovery days, no stop-based fundability claim, no reserved access. High reasoning for methodology, Medium for implementation.

### HYP-002 implementation A checkpoint
Operator reports plan registered. Synthetic signal, paired execution and inference cores implemented; expected 150 tests after PR merge. Do not run directional historical evaluation yet. Next integrate full discovery-only runner with all artifact hashes, exact coverage reconciliation, daily and per-slot audit, overnight/overlap handling, risk and minimum-sample screens, flat/long/placebo and all frozen gates. No plan tuning. Medium engineering, High for interpreting eventual results.

### Current checkpoint — HYP-002 runner
Core merged per operator/main. Full fixed historical runner implemented, expected 155 regression tests. After both CI checks pass, merge and pull, run full local suite, check clean tracked tree and confirm private authorization and frozen code. Run python -m goldedge.hyp002_runner --confirm-authorized --confirm-frozen once. Preserve report, compressed active marks and all audit artifacts; no repeat after any attempt without review. Send report output for High reasoning interpretation. No reserved access, no paid challenge or actual trades. If errors, do not rerun or edit plan before documenting.

### Parallel engineering checkpoint — Performance Engine V2 A
HYP-002 running, 155 tests passed per operator. Experimental fast replay and synthetic benchmark on separate branch; do not merge/pull until current run ends and evidence preserved. See docs/PERFORMANCE_ENGINE.md. Expected 161 tests after merge, benchmark both repeated/diverse patterns; no historical rerun, no deployment or performance claim before equivalence. Continue HYP-002 interpretation independently.

### Performance B1 checkpoint
PR49 expanded to include multicore synthetic benchmark. After reference attempt completes and evidence is preserved, merge if CI passes, expected 164 tests; run both Stage A benchmark patterns and python -m goldedge.parallel_benchmark --workers 1 2 4 --replicates 20000. No production integration or full historical repeat yet.

### Performance B2 checkpoint
PR49 includes bounded synthetic daily batch replay with chronological exact risk reduction and carry fallback. Expected 170 tests after merge. After current HYP-002 finishes and evidence preserved, verify tests and benchmark A, B1, B2; B2 command python -m goldedge.batch_replay --days 10 --ticks-per-trade 3000 --workers 1 2 4 8 16. No production or historical repeat. Keep original code frozen while reference run active.

### Current checkpoint — HYP-002 rejected
Reference attempt aec7fa96-6b46-416b-9a78-49fa6faddb0a completed in 1768.54s, both hypotheses rejected. See docs/HYP_002_RESULTS.md and GE-MKT-008. Verify report/plan/code/artifact hashes and registry locally before pulling PR49, preserve evidence. Then CI and expected 170 tests plus synthetic benchmarks A/B1/B2. No historical rerun; High reasoning for independently motivated next hypothesis with economic hurdle and literature review. No holdout or paid challenge. Result documentation appended to PR49 to avoid conflicting journal/checkpoint branches; experimental engine remains unqualified.

### Performance profiling checkpoint
PR49 merged, operator reports OK and all three synthetic benchmark families exact. Best measured B2 2.719x at 4 workers; see performance document. Next merge profiling PR after CI, run expected 172 tests and python -m goldedge.profile_replay --days 5 --ticks-per-trade 10000 --pattern diverse --top 20. Use profile to choose compilation/vectorization target; do not claim historical speedup. HYP-002 seven output hashes verified, separate report/registry not explicitly confirmed. No reserved data.

### Performance C2a checkpoint
Profiler passed per operator, 2.632x gzip-inclusive synthetic. Fixed-point arithmetic prototype on new PR, expected 177 tests. Run grid benchmark diverse and repeated after CI/merge; no production use yet. Prior local exact regression count 172 not explicitly supplied. Decide compiled batched arithmetic/risk path based on measured marginal benefit. No historical replay or new strategy outcomes.

### C2b checkpoint
Grid benchmark exact both patterns. Native Polars price preparation component implemented; expected 182 tests, then benchmark_native_prices diverse/repeated. Price-only, not complete replay; no new dependency. Decide integration based on measurements, then separate preregistered historical engineering qualification and HYP-003 literature/design. No reserved data or historical rerun.

### Current checkpoint — C2b closed
182 tests verified locally; native price exact but not adopted due to measured overhead. See performance document. Proposed bounded historical engineering qualification in docs/PERFORMANCE_QUALIFICATION.md; implementation and registration pending. No Windows action until new qualification code and plan reviewed. Do not rerun HYP-002 or open reserved data. Return to new research after qualification.

### PERF-QUAL-001 implementation checkpoint
Merge runner PR after CI; full suite expected 186 tests. Register python -m goldedge.perf_qual --register; run python -m goldedge.perf_qual --confirm-authorized --confirm-frozen only within confirmed private permission. One attempt, 28 days, engineering only. No historical access performed remotely. Review result before choosing engine for new research; HYP-003 next.

### Current checkpoint — PERF-QUAL-001 passed
Operator historical engineering exact match, 2.72x total cached, 2.71x grid, 28 days/1801550 ticks. Preserve report and ledger evidence; see docs/PERFORMANCE_QUALIFICATION.md. Cached provisional candidate only for compatible fixed-size time-only configurations; reference remains canonical, new designs require intended-use tests. Stop micro-optimization. Next High reasoning for HYP-003 independent literature screening (pre-2022 only), economic mechanism and preregistration before directional outcomes. No reserved data or paid challenge.

### Current checkpoint · LIT-002 research handoff, 29 November 2026

The [trading research library](research/lit-002/README.md) completes the next literature milestone. The first proposed directional question uses the externally observed payroll surprise. Its [84-date discovery inventory](research/lit-002/release-inventory.md) is ready for an availability-only audit. Start with original survey timestamps, coverage and rights. Run the sparse-design power check before any market-data join. Defer if the documented [HYP-003 gates](research/lit-002/hyp-003.md) fail. No strategy engine run or Windows command is due at this checkpoint. Use Medium for source collation and High for statistical design review. Consult the [ranked alternatives](research/lit-002/roadmap.md) if the proposal cannot proceed.

### Current checkpoint — mechanism triage 001
LIT-002 merged. Payroll HYP-003 remains proposed only, deferred on practical feasibility grounds, not rejected. See research/MECHANISM_TRIAGE_001.md for power illustration, new source review and separate E0 session-range breakout candidate. Next freeze an outcome-blind timestamp-only intended-use protocol for that candidate; no price crossing/return study yet. Use High for design, Medium for implementation. General trading encyclopedia to continue separately when Work allowance permits. No Windows action until a new registered diagnostic is ready.

### Current checkpoint — ORB-COV-001
Fixed timestamp-only morning range diagnostic implemented, plan experiments/orb-cov-001.json, method research/ORB_COV_001.md. Merge after CI, expected 193 regression tests. Register python -m goldedge.orb_cov --register then run with --confirm-authorized --confirm-frozen. No price outcomes, no payroll audit, no reserved data. Evaluate annual timing gate before any directional design. No rerun to tune coverage.

### Current checkpoint — ORB-COV-001 passed
Operator all7 annual timing gates, 1800/1827 ready, base/stress minute entry proxies >99.98%, all noon exit proxies. Verify local report/days/ledger hashes. See research/ORB_COV_001.md and GE-MKT-009. HYP-004 distinct breakout design proposed in research/HYP_004_DESIGN.md, not registered; High reasoning for synthetic power and final execution/statistical design review before outcomes. New fixed noon exit semantics require intended-use qualification; no reuse of HYP-002 hold-from-fill as-is. No historical strategy run, no reserved data. General encyclopedia separate.

### Current checkpoint — HYP-004 power review completed
Read research/HYP_004_POWER.md and HYP_004_DESIGN.md. Synthetic 1500 panels/7500 scenario evaluations, conditional power only. Retain proposed design and gates, one candidate only. Next Medium reasoning: implement fixed-noon execution, strict cutoff and causal breakout signal, single-arm bootstrap, local coverage binding and adversarial synthetic tests. Final protocol and registration after review. No historical strategy execution yet, no reserved access. No local NumPy installation required unless reproducing optional planning script.

### HYP-004 core implementation
Core and single-candidate inference implemented; expected 206 tests. Merge after CI, run regression suite. No historical CLI yet. Next continuous account runner, coverage binding and promotion gates; review before final registration. Keep original execution engine unchanged; use new reference arithmetic, no optimization claims.

### HYP-004 continuous runner checkpoint
Continuous account/coverage/promotion components implemented, five tests, expected 211. CI/local verification pending. No historical CLI yet. Next freeze final protocol and orchestration with provenance/partial outputs, verify local coverage evidence before any price run. No reserved access.

### Current checkpoint — HYP-004 frozen discovery runner
Final protocol and CLI implemented, expected 214 tests. Merge after CI, pull and test, verify coverage using python -m goldedge.hyp004_runner --verify-coverage, register with --register, then execute once with --confirm-authorized --confirm-frozen. Do not modify code or run concurrent attempts. Preserve report and seven artifact hashes; High reasoning for outcome review. No reserved data or funded trading.

### Parallel engineering checkpoint — V3
While HYP-004 reference runs, reusable shared execution and cached breakout adapter plus synthetic gzip benchmark implemented on separate PR. Do not merge/pull until reference result and hashes preserved. Expected 218 tests, then benchmark_breakout diverse/repeated. No historical qualification yet, no strategy changes. Reusable batching and risk reduction later if useful.

### Incident checkpoint — HYP-004 interrupted
Native crash operator report, no final result. Preserve original partial artifacts. PR64 now includes recovery primitives and incident recorder. Once stopped, CI passes, merge/pull and test (expected221), then run python -m goldedge.recovery_checkpoint --record-interrupted-hyp004 --confirm-process-stopped. Do not rerun HYP-004. Next qualify checkpointed isolated replay before controlled linked recovery. See docs/PERFORMANCE_ENGINE.md. Root cause unresolved.

### V3 checkpointed batches prototype
Operator reports PR64 merged/local steps done, exact incident hash not supplied. New synthetic spawn/checkpoint/reducer prototype and four tests, expected225. Merge after CI, test and run checkpoint_breakout with --days 10 --ticks-per-trade 10000 --workers 4 --pattern diverse --output local/checkpoint-bench-v3, repeat for warm resume. No historical rerun. Next qualify storage/performance and historical loader/continuous carry path; original interrupted attempt stays preserved.

### PERF-QUAL-002
Synthetic scaling passed all worker counts, provisional eight workers. New fixed historical engineering qualification (not HYP-004): python -m goldedge.perf_qual_v3 --register then python -X faulthandler -m goldedge.perf_qual_v3 --confirm-authorized --confirm-frozen. Expected228 tests. Compare full state and audit hashes; no profitability output. Historical continuous carry and controlled recovery authorization still pending; do not rerun HYP-004. Record report hash and timings after local run.

### Continuous recovery
PERF-QUAL-002 passed operator report; see PERFORMANCE_ENGINE.md for hashes and timings. Continuous checkpoint prototype now preserves active positions and exact account state across isolated synthetic chunks. Four tests expected232; CI pending. Next qualify continuous historical adapter on fixed engineering interval and bound state storage, then explicitly authorize linked HYP-004 recovery. No historical hypothesis rerun yet.

### PERF-QUAL-003
PR67 merged and tests operator-reported complete. New fixed historical continuous crash qualification, expected235 tests. Run python -m goldedge.perf_qual_continuous --register then python -X faulthandler -m goldedge.perf_qual_continuous --confirm-authorized --confirm-frozen. Deliberate child crash expected internally, final engineering_exact_match and reused=1. Next full archive runner and explicit recovery authorization. No HYP-004 rerun.

### HYP-004 recovery runner
PERF-QUAL-003 exact match operator-reported, evidence in PERFORMANCE_ENGINE.md. Recovery runner and one-attempt policy committed for review; expected238 tests. After both CI jobs and local tests pass, ensure no previous worker/controller processes running and adequate disk space. Start only with python -X faulthandler -m goldedge.hyp004_recovery --start-recovery --confirm-authorized --confirm-frozen --confirm-process-stopped. If interrupted, inspect error and confirm stopped; same command with --resume instead of --start-recovery. Do not resume integrity failures blindly. Preserve original attempt. No code/environment updates during recovery. If final report exists but registry unfinished, manual reconciliation required. Full execution and strategy outcome pending. No reserved data access.

### 30 Nov 2026 — COST-001 and V4 parallel research handoff
See [session handoff](research/SESSION_HANDOFF_2026_11_30.md), [comparative economics](research/COST_001_MARKET_ECONOMICS.md) and [HYP-004 evidence reconciliation](research/HYP_004_RESEARCH_RECORD.md). PR72 design and isolated scenario arithmetic only; no emails required for development, no empirical broker calibration. The later checkpoint below records the completed local recovery verification. No reserved data. High for research review, Medium for V4 implementation.

### Latest checkpoint — HYP-004 recovery resolved | 30 November 2026
Local linked recovery is complete: attempt `3944eee1-459f-4fb9-a9cb-75a94e7172f0`, registry `rejected`, report SHA `8e4ce46c35c37f79008dc5ae7339d01ff66d88811ef5b8bb0541d7049b366988`; all seven artifact hashes verified. See docs/research/HYP_004_RESEARCH_RECORD.md. Do not rerun, resume, retune, or access reserved data. The original interrupted attempt remains preserved. PR #72 merged at `8347681` after Windows and Ubuntu checks passed. No merge without explicit approval. Broker calibration remains a separate, unregistered workstream; no orders.

### 30 November — COST-001 foundations
COST-001 draft and read-only collector design recorded. Obtain FTMO written collection/retention/derived aggregate permission, inspect current symbol specifications only, confirm API compatibility in isolated environment. No 2026 price collection by default (holdout), prospective collection 2027 after freeze. No orders. Separate engineering V4 and encyclopedia workstreams. No change to frozen hypotheses or production code.

## GoldEdge automation roadmap — next session

V1 deterministic and live AI demos passed in operator-run Windows PowerShell. Deterministic replay skipped the completed task. The live read-only AI task completed on attempt 1 with exit 0, requested `gpt-6-luna`/low, 10,496 input / 3,712 cached / 10 output / 0 reasoning tokens, 3,064 ms and final SHA256 `b1acbf4574f2ee5da9d9d8c4d31716b6a43358003707715e88795d17ee0599c8`. Actual model and effort remain unknown because JSONL did not expose them. Full evidence and controller limits are in [GOLDEDGE_AUTOMATION_V1.md](GOLDEDGE_AUTOMATION_V1.md). The Windows PowerShell operator report is retained as reported evidence.

Main includes PR #72 at `8347681`, Controller V1 PR #73 at `2b42e5b` and PR #74 at `a97f9c0`. The sequential integration work is complete. Preserve the main checkout’s dirty registry and JForex collector files.

V2 roadmap, highest priority first:
1. Write-enabled autonomous engineering qualification. First add an allowlisted task manifest, scoped writable roots, human approval gates for staging/committing/pushing, dry-run diffs, and synthetic failure tests. Keep research registries, manifests, frozen plans, checkpoints, reports, reserved and historical datasets outside writable roots. Never automatically change a frozen protocol or touch operator changes. Write mode stays disabled until the tests, sandbox policy and path-isolation checks are reviewed.
2. Remote management. Define an authenticated, least-privilege control plane with explicit queue operations, signed task identities, idempotency, audit logs, cancellation, and bounded outputs. No remote endpoint or token is configured in V1. Threat-model before implementation. Do not expose local credentials or permit arbitrary shell/task injection.
3. Usage monitoring. Prototype read-only account/rate-limit discovery only after verifying a supported authenticated interface and response schema in the operator environment. Unknown, stale or unavailable quota data must stop new AI work. No purchase or API-billing fallback.
4. Future PR operations. Keep repository credentials in the trusted host and qualify each approval boundary separately. Preserve the dirty local registry/JForex files and require explicit approval before merge to main.

Do not start these V2 tasks until separately assigned. No additional AI smoke tests are needed for V1. No reserved data, historical experiments or orders are authorized.

### 1 December — Controller V2.1

The [offline qualification guide](GOLDEDGE_AUTOMATION_V21.md) records synthetic fixture review, the threat model and the V2.2 procedure. Keep live write mode disabled until independent OS isolation checks and explicit authorization. V1 live qualification need not be repeated.

### Trading education checkpoint — Aronson Study 004 | 2 December 2026

The source, contents and progress map are verified in [Study 004](encyclopedia/study-004.md). High-priority Chapters 1, 3–6 and 8–9 received deep, section-led study; Chapters 2 and 7 were selective; relevant notes were consulted selectively, the full note set and low-priority appendices were deferred except for the targeted Appendix proof. Before the next new directional experiment, review the separate [methodological gap assessment](encyclopedia/study-004-gap-assessment.md). No frozen protocol, market data, backtest or active acquisition worker was accessed or changed. HYP-002 and HYP-004 remain closed.

### Trading education checkpoint — Pardo Study 005 | 2 December 2026

See [Study 005](encyclopedia/study-005.md) for source verification, complete 14-chapter relevance map and resumable batch checkpoints. The verified 2008 second-edition EPUB extracts cleanly but is reflowable and has no printed-page map. All high-priority Chapters 3 and 5–14 were deeply reviewed; medium Chapters 1–2 and 4 were selective, with Ch. 9 search-algorithm implementation details selective. Read the separate [methodological gap assessment](encyclopedia/study-005-gap-assessment.md) before considering any future parameter search or directional experiment. Do not change `docs/RESEARCH.md` or its partitions: 2015–2021 discovery, 2022–2023 chronological walk-forward, 2024–2026 one-use sealed final, 2027+ reserve/prospective. No market data, backtest, optimization, reserved partition, hypothesis or acquisition worker was accessed or changed. HYP-002 and HYP-004 remain rejected and closed. Draft PR only; no merge to `main` without explicit approval.
