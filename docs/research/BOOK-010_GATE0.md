# BOOK-010 - Volman Gate 0 Engineering Baseline

Date: 2026-12-03
Status: SYNTHETIC_PROTOTYPE_REGRESSION_PASSED
Historical execution: BLOCKED
Reserved validation: BLOCKED
Live execution: BLOCKED

## Objective

Translate Bob Volman's Forex Price Action Scalping
into systematic, testable GoldEdge strategy components.

The implementation is source-inspired and does not
claim exact replication of discretionary trading.

## Implemented strategy families

- BV010-S01: Double Doji Break
- BV010-S01.W: Wider-dispersion DD variant
- BV010-S02: First Break
- BV010-S02.E: EMA-lag FB variant

Remaining primary families:

- BV010-S03: Second Break
- BV010-S04: Block Break
- BV010-S05: Range Break
- BV010-S06: Inside Range Break
- BV010-S07: Advanced Range Break

## Implemented infrastructure

- Causal 70-event quote bars
- Full-pip midpoint chart representation
- Original bid/ask preservation
- EMA20 with 100-bar warm-up
- Confirmed swing detection
- Trend and pullback measurement
- Automatic impulse-context prototype
- Automatic DD and FB signal detection
- Conservative defended-obstacle filtering
- Projected structural risk and spread filtering
- Fixed and dynamic structural exit overlays
- Entry and exit latency
- Adverse slippage and commissions
- Independent emergency-stop timing
- Entry invalidation diagnostics
- Duplicate-position prevention
- Gap censoring and indicator resets
- Frozen, immutable baseline configuration

## Management overlays

- BV010-X00: Fixed bracket control
- BV010-X01: Initial structural protection
- BV010-X02: Dynamic structural protection

## Operator verification

Python: 3.13.17
Base commit: 0ae451b

Existing regression tests: 306
New BOOK-010 tests: 157
Total tests passed: 463
Elapsed seconds: 18.599
Exit code: 0

No historical market backtest performed.
No reserved validation data accessed.
No live execution performed.
No Codex used for this implementation.

## Integrity fingerprints

Original research baseline SHA256:

c1cf9f42103a826705ee515d8f3ed8d4753c5e2e50b559b69e0dfd3e9d044e7a

Tracked engineering configuration file SHA256:

848cac6e04f620ed3838fb32144105fa3e1dac4eab35e10a0c672776e04be4fc

Unchanged central registry SHA256:

4af60feb9801cf4afecf4edbe62af63f143d6ac8af0be35b6c3b3f5c931135f3

## Adversarial review

Four findings were investigated:

1. Stale impulse context after new favorable extremes.
2. Missing explicit data-gap handling.
3. Coupled technical and emergency exit timing.
4. Setup invalidation during pending entry latency.

Corrections and regression fixtures were implemented.

Submitted market orders remain eligible for execution
after observed setup invalidation. The invalidation is
recorded rather than assuming successful cancellation.

Positions crossing invalid synthetic data gaps are
censored, not assigned fabricated exit prices.

## Remaining limitations

- Source-feed equivalence is unverified.
- Quote updates are a proxy for original tick events.
- Impulse selection uses a conservative fixed-window
  interpretation, not a fully validated structural model.
- First-break observation before completion of the
  initial pullback bar remains unresolved.
- Discretionary context and meaningful-pivot rules
  remain approximations.
- Not all DD and FB variants are implemented.
- Obstacle detection is deliberately conservative.
- Per-family independent shadow evaluation is pending.
- Synthetic costs are not historical broker calibration.
- The 120-second gap threshold is synthetic only.
- Censored observations require explicit treatment
  in future performance analysis.
- Performance on large datasets is unqualified.
- Continuous source crosschecking remains incomplete.
- Independent implementation review remains pending.
- Five primary strategy families remain unimplemented.

Passing synthetic tests establishes behavior against
the implemented specifications, not profitability,
source fidelity or FTMO suitability.

## Next authorized research phase

Gate 1 preparation:

1. Verify reset closure and research governance.
2. Inventory available EURUSD discovery data.
3. Qualify event ordering and data integrity.
4. Establish chart-proxy suitability.
5. Calibrate execution costs and fill assumptions.
6. Resolve historical session, calendar and gap policies.
7. Review strategy definitions and unresolved limitations.
8. Preregister discovery experiments and comparisons.
9. Obtain explicit historical execution approval.

Do not optimize parameters, access reserved validation
or run live orders as part of Gate 1 preparation.

The original research package remains under:

local/research/BOOK-010/

The source book and local registry must not be committed.
