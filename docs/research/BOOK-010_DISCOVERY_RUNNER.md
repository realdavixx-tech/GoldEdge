# BOOK-010 — Discovery runner checkpoint

Date: 2026-12-03. Base: merged PR #103 (2f18739fec16bf82c165b5de5c014bc048b15ca0).

## Scope

Build the restricted EURUSD input and replay/reporting infrastructure for the proposed 14-comparison exploratory matrix in [Gate 1](BOOK-010_GATE1.md). Historical execution is **blocked**, including if the single release flag is edited. No actual market file, registry or broker connection accessed by this implementation assignment.

- `price_action_discovery_data.py`: enumerate exactly 1,827 discovery weekdays, retain the 11 known missing dates, verify the existing private QA report fingerprint, sidecar identities, size, SHA-256, row counts and aggregate inventory fingerprint. Recheck exact Parquet bytes before decoding; reject off-grid, crossed, null, nonfinite or unordered quotes, unexpected schema or out-of-session rows. No file glob of protected years.
- `price_action_discovery.py`: 14 fixed proposed configurations; independent DD/FB execution, raw-event observed liquidation mark inclusive of costs, closed trade net, adverse market slippage, trade/gate/invalidation/emergency/terminal diagnostics, per-day evidence files, annual and aggregate reports. One standard lot is a provisional common fixed exposure for comparison only (not a position-sizing recommendation or FTMO risk model). USD value $10 per pip. No sizing optimization.
- Every calendar weekday is recorded; no selection based on subsequent exit availability. Missing, insufficient-context and unresolved days receive null daily P&L, not zero. Preserve known closed trades and conditional marks on these days. Report observed-complete days separately. Conditional observed drawdown stitches complete days; it is not the true equity path through missing exposure and cannot support an account breach probability.
- Long and reversed-direction comparison market fills use the strategy's realized entry/exit event interval and identical quantity, commissions and adverse market-fill slippage. These are descriptive ex-post exposure-matched controls, not independent deployable strategies or fully risk-matched placebo simulations. Market exit costs differ from resting target execution; do not infer statistical superiority from these controls alone.
- `tests/test_price_action_discovery.py`: 15 synthetic test methods, including in-memory Parquet, costs/mark accounting, incomplete-day handling and fail-closed release. Expected total 500 tests (CI not yet verified).

## Operator-reported synthetic throughput

Benchmark revision `0ce57b4fca85ecfe979e2b0eff5a48fe246d07f0`: 16 synthetic days, 16,000 fabricated quotes per day, 14 variants. 1/4/8/16 workers took 19.958/5.420/2.880/2.196 seconds, with identical report fingerprint `aa60bbc39003f638bb29b844c4dc4b6b91c2c6819ddb75cf557fe4f9d7d03369`. Peak tested speedup 9.086x. Linear extrapolation to 29.45M raw ticks at 16 workers is 0.0702 hours (4.21 minutes), not a measured market-data runtime. Fabricated chart and trade complexity, process scheduling, decoding and durable writes can affect throughput.

The internal batch now defaults to 16 workers, bounded batches of at most 32 day tasks, ordered results and parent-only evidence writes. Added synthetic parity coverage of the actual worker/loader path. Two earlier CI attempts failed three accounting assertions; first a warmup gap mismatch, then absent expected fixture trades after a timing adjustment. The latest correction reuses the already qualified 120s fixture for accounting and separately tests the compressed 60s trading fixture. Do not claim the correction passed until latest CI verifies it. The historical matrix and source data are unchanged.

## Outstanding release gates

1. Review and verify new CI. Independently qualify implementation and source fidelity; keep Gate 0 immutable.
2. Run an isolated synthetic throughput benchmark before using the 29.45M-row archive. The initial sequential per-variant reference runner repeats chart computation across configurations; actual full-sample runtime is unknown. Do not optimize trading thresholds; share or accelerate identical computation only with parity tests.
3. Confirm account-specific commission. Freeze cost/latency/limit-fill assumptions and uncertainty; freeze the comparison plan, fixed exposure, economic hurdle, missing-day decision, minimum sample and benchmark scope. No historical optimization or promotion from exploratory results. Formal inference requires a new preregistered family following the existing protocol.
4. Implement the authorized registry-bound release entry point, including code/input/plan hashes, unique attempt and output directory, isolated failures, artifact verification, progress/checkpoint policy and central registry recording. The present internal batch primitive is not a released operational runner. Per-day files use exclusive creation and fsync; interrupted files/attempts must remain evidence and must not be silently reused.
5. Explicit operator approval of the exact discovery release; 2015–2021 only. No walk-forward, sealed, reserve, trading, acquisition or Codex access.

No strategy profitability, exact author replication or FTMO suitability established.
