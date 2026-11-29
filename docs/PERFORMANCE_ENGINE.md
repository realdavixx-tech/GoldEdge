# Performance Engine V2 | stage A | 2026-11-29
HYP-002 reference run in progress on operator PC. Do not merge/pull this branch or modify any local goldedge files before that attempt finishes: ledger.code_hash() traverses goldedge, including new files, and the reference code hash must remain stable. No new registry attempt, historical replay, or inspection of directional outcomes by this optimization.

## Implemented experimental core
- Share the two identical-direction execution states across four matched time-only arms; accounts, P&L and audits remain independent. Reuse reference Replay events and ScenarioRun settlement.
- Avoid constructing four full snapshots at every open/pending quote; terminal events and boundaries use reference snapshots.
- Bounded 32,768-entry caches for exact Decimal side rounding and stress quote adjustment. Same decimal arithmetic, no approximate integer/float rounding. Default unmodified Decimal context assumed; not general multi-context cache.
- Cache NY date over actual local midnight intervals, not fixed 24h assumptions.
- Synthetic-only benchmark with identical decisions, trade records, path state, metrics, issue flags, and hash of exact active CSV text. Both cache-friendly and diverse deterministic price patterns. Six new tests include DST, adverse rounding, expiry, unresolved/overnight exposure. Original historical runner unchanged.

## Benchmark
After HYP-002 finishes and report/registry hashes are preserved, merge after CI and pull. Run full suite (161 expected).
python -m goldedge.benchmark_replay --days 3 --ticks-per-trade 3000 --repeats 3 --pattern repeated
python -m goldedge.benchmark_replay --days 3 --ticks-per-trade 3000 --repeats 3 --pattern diverse
Reported median and individual runtimes; exact equivalence mandatory. Timing excludes disk/gzip, archive loading, inference and parallelism, so cannot extrapolate to full backtest. No measured speedup yet. Synthetic data only; no ledger writes.

## Next stages
B: profile reference and candidate on representative synthetic workloads, including compressed output and archive-shaped data; batch I/O and vectorize timestamp/price transforms only with exact equivalence. Parallelize independent cost scenarios and bootstrap block lengths with deterministic seeds and single parent evidence writer; preserve chronological account state and use serial fallback for cross-day exposure. Benchmark worker counts 1/2/4/8/16 rather than assume all cores improve throughput. C: evaluate compiled fixed-point kernel (Numba/Rust) only after exact decimal-grid validation, overflow and boundary tests; preserve conservative mark-to-market, missingness and cost semantics. D: require exact result equivalence on a separately authorized, logged engineering workload before any future research adoption; no rerun of completed HYP-002 merely to optimize or change its result. Any tolerance or algorithm change requires explicit documented review before outcomes.
10–50x is aspirational, not promised. No changes to registered hypotheses, acceptance thresholds or protected partitions.

## Stage B1 — independent process parallelism
Added synthetic-only goldedge.parallel_benchmark, Windows-compatible spawn workers. Two independent full chronological scenario jobs and four independent bootstrap-length jobs; never partition an open account path. Each bootstrap job runs unchanged reference RNG/seed and both paired arms together. Worker count capped by task count; no claim of 16-way scaling yet. Parent compares complete scenario output and mark hashes against serial fast reference and bootstrap output across worker counts. Three synthetic tests compare spawned results with original replay and inference. Run after HYP-002 ends: python -m goldedge.parallel_benchmark --workers 1 2 4 --replicates 20000. Expected combined regression count 164. Timings include process startup and fixture generation, exclude historical I/O and gzip; no measured acceleration yet. Future B2 requires safe bounded daily/slot batches with chronological reduction and carry fallback, not independent daily account resets. No changes to running reference or registry.
