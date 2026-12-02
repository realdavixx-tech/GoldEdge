# Study 009 · GoldEdge applicability and Astra handoff

The most immediate gain is better specification of events, label availability and the complete procedure being evaluated. Python, NumPy and Polars can support a simple baseline with these properties. Model capacity earns its place only through incremental executable net value and acceptable account paths under the frozen research process. [Methodology matrix](study-009-methodology-matrix.md)

## Data capability and qualification

| Instrument | Documented availability | Qualification limit |
|---|---|---|
| XAUUSD | Existing discovery bid/ask archive and technical QA | Qualification is use-specific. Earlier timing or replay checks do not qualify a new event population, clock, label or broker fill. |
| EURUSD | Existing sampled comparison data and partial London discovery acquisition reported | Sample format checks and partial archive do not establish joint annual timing readiness. |
| GBPUSD and USDJPY | Provider preflight and partial source-hour acquisitions reported in the FX workstream | Neither earlier sampled manifest included these peers. A later source acquisition snapshot supersedes that narrow availability statement. Joint readiness remains unconfirmed here. |
| US100 | Existing sampled data, matched source preflight and partial discovery bulk acquisition reported | Partial converted sessions and source integrity are distinct from complete annual technical and intended-use qualification. |
| US500 | Existing selected hours in the four-market sample | Comparable extended intraday coverage is planned or unverified for this study. |

Availability means the data type or a limited sample exists. Acquired means source intervals were recorded. Qualified means the specific calendar, features, quote-age, synchronized legs, entry/exit handling and intended-use gates have passed. This study used only checked-in documentation. Acquisition status comes from the dated 1 December 2026 snapshots in the acquisition branch, rather than a live progress check. [Market sample and FX feasibility](../research/EURUSD_LONDON_HANDOFF_FEASIBILITY.md) · [FX acquisition status](https://github.com/realdavixx-tech/GoldEdge/blob/8d35b94/docs/research/FX_LONDON_HANDOFF_DATA.md) · [US100 acquisition status](https://github.com/realdavixx-tech/GoldEdge/blob/8d35b94/docs/research/US100_DISCOVERY_DATA.md)

Quotes can support causal spread, quote-age and price state inputs. A trade tape with quantity is required for trade-volume methods. Depth, cancellations and realized fills are separate observations. For cross-instrument features, audit per-leg age, clock skew and DST by session. An as-of join alone does not ensure every leg is fresh or tradable. Require an explicit release and revision clock for external observations. [Studies 001](study-001.md), [006](study-006.md) and [007](study-007.md)

## Adoption order

| Category | Application |
|---|---|
| Essential research knowledge | Feature availability and label-end lineage, fold-local preprocessing, chronological nesting, a complete experiment family and paired execution-aware baselines. Purge label overlap where the split requires it and account for dependence separately. |
| Potential future infrastructure | Auditable interval provenance, boundary diagnostics, sparse overlap counts and batch processing once a registered use calls for them. Monitor detected changes as alerts under a declared response policy. |
| Conditional strategy development | Event sampling, triple-barrier targets, fractional features, entropy, or meta-labeling. Each requires a predictive rationale, suitable data and simpler comparators. Synthetic paths can probe assumptions. |
| Unnecessary complexity at this stage | CPCV as a second validation architecture, expansive learner searches, HRP for unqualified sleeves, bespoke process engines and GPU or quantum pipelines without a measured bottleneck. CSCV/PBO and DSR can be optional discovery diagnostics if their inputs support them. |
| Unsupported by available quote observations | Executed-volume, signed-trade impact, market-wide toxicity, order cancellation and depth models. Quote update intensity can be defined and evaluated separately. |

The i9-13900KF, 32 GB RAM and RTX 3080 are operator-provided specifications. Start design estimates with bounded CPU scans, projected columns and sparse event intervals. Avoid wide dense tick copies, tune worker counts to memory and verify identical clocks and states across chunk boundaries. A batch retry needs deterministic ownership of rows and documented warm-up. Measure peak memory and I/O before proposing GPU acceleration, which may help selected dense workloads after data transfer. The hardware was not benchmarked in this study. [FML-016](study-009-methodology-matrix.md#fml-016)

## Astra's later five-strategy assignment

For every proposed strategy, describe a counterparty or constraint, observation, expected response horizon, cost channel, failure condition and shared risk exposures before deciding whether to fit a model. An economic difference must survive comparison of inputs, participant mechanism, shared USD/equity/volatility exposure and common bad states. Changing a learner or target window alone does not supply a fifth edge. [Study 008 mechanism matrix](study-008-mechanism-matrix.md)

1. Define the decision population and clock. Record the observed-through time for each raw value, known-at time for vintages, feature warm-up and latest valid execution quote. Use past-only transformations fitted inside training. Document whether the prediction horizon is wall time, event time or a competing-barrier path.
2. Define a net economic target and comparator. Fix entry, spread treatment, latency, nonfill, timeout and exit rules. Use the same opportunity set and book zero exposure on passes. Compare to the underlying signal with no overlay and well-defined non-ML alternatives, including the frozen matched exposures and placebo where applicable. A regularized linear model is a further simple benchmark if model fitting is justified.
3. Build the candidate family before outcomes. Count features, labels, thresholds, models, market choices, objective functions, risk overlays, selection rules and revisions that could alter the selected claim. Keep preprocessing, feature ablations, refits and calibration inside time-ordered training. Cross-fit any learned primary signals within training. Keep a complete trial log and follow the frozen Holm and centered block-inference procedure.
4. Require the paired lower bound on incremental net value, positive absolute net performance, the frozen economic hurdle and the declared cost stress. Verify causal performance across years and qualified instruments. Reject improvement that vanishes at comparable exposure/turnover, relies on a few episodes, unstable features, unrealistic fills or additional tuning against an evaluation set. Record inconclusive where precision is inadequate.
5. Freeze the complete procedure before chronological evaluation. Discovery is 2015–2021, walk-forward is 2022–2023, sealed final is 2024–2026, and 2027 onward is reserve. Treat outer data used for redesign as consumed for that claim. CPCV paths cannot provide a new partition. [Frozen protocol](../RESEARCH.md)
6. Track open marked equity on executable sides when assessing path risk. Record daily reset and intraday loss floors, total loss floor, target ordering, synchronized positions, gaps, spread stress, consecutive losses, fees, financing and unresolved paths under the eventual account terms. Existing day-block bootstrap requires eligible flat-boundary days and estimates breach over a horizon. Its current output is not a target-first probability. The additional account logic would require separate authorization and evidence. Winning classification or a high Sharpe can coexist with failure at an account boundary. [Portfolio and risk](risk.md)

### Design pseudocode for later authorized use

```text
for each frozen, time-ordered evaluation fold:
    train = permitted rows whose inputs and outcomes are known by fit cutoff
    within train, choose the complete recipe through earlier-only inner folds
    refit transforms, learner and timed calibration using allowed training rows
    for each evaluation decision in clock order:
        construct features from observations available at the decision
        record base action and optional model action before its outcome
        apply the same execution and independent account controls to both
    retain costed matched differences and ordered open-equity marks
```

This describes evidence requirements and is not an implemented strategy or an amendment to the protocol. Study 002 informs causal relative-price construction. Study 003 informs sizing. Studies 004 and 005 govern trial accounting and independent evaluation. Studies 006 and 007 distinguish features from returns and quote observations from fill evidence. Study 008 grounds the mechanism before the model is chosen.
