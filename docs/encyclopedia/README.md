# GoldEdge trading encyclopedia

Edition 1 · 2 December 2026. A general reference across instruments, trading styles and research traditions. Start with the question, open one module, then follow its evidence IDs. [Catalog of individual entries](catalog.md) · [Coverage and unfinished work](coverage.md) · [Source bibliography](sources.md)

| I want to understand… | Read |
|---|---|
| Which distinct mechanisms, evidence and readiness gates should guide strategy discovery? | [Consolidated mechanism index](STRATEGY_MECHANISM_INDEX.md) · [Astra discovery handoff](ASTRA_DISCOVERY_HANDOFF.md) |
| How to tell whether a target or only its hedge corrects, and what execution the model assumes | [Study 012](study-012.md) · [Strategy matrix](study-012-strategy-matrix.md) · [Implementation cards](study-012-strategy-cards.md) · [Current data and FTMO fit](study-012-applicability.md) |
| A named strategy, its normal use, entry/exit, required data, failure modes and falsifiable comparator | [Strategy catalog](strategies/README.md) |
| The formula, lag, redundancy or meaning of an indicator | [Indicator catalog](indicators/README.md) |
| Instrument differences, price formation, chart representations and auction terminology | [Market mechanics](mechanics.md) · [MC-017 expected-return decomposition](mechanics.md#mc-017) · [Derivatives](derivatives.md) |
| Holding horizons, discretionary charting and trade management | [Trading styles](styles.md) |
| Execution, transaction costs, risk budgets or diversification | [Institutional execution](execution.md) · [Portfolio and risk](risk.md) |
| Regimes, statistical arbitrage, factors, ML or model evaluation | [Quantitative methods](quant.md) · [Research methodology](methodology.md) |
| Financial ML labels, event clocks, dependency, validation and incremental net value | [López de Prado Study 009](study-009.md) · [Methodology matrix](study-009-methodology-matrix.md) · [Astra handoff](study-009-applicability.md) |
| Practical futures strategies, executable assumptions and GoldEdge alternatives | [Carver Study 010](study-010.md) · [All 30 strategies](study-010-strategy-matrix.md) · [Implementation cards](study-010-strategy-cards.md) · [CFD assessment](study-010-applicability.md) · [Astra handoff](study-010-astra-handoff.md) |
| Intermarket clocks, legitimate lead–lag, economic shocks and common-factor exposure | [Laïdi Study 011](study-011.md) · [Mechanism matrix](study-011-intermarket-matrix.md) · [Rule cards](study-011-strategy-cards.md) · [Readiness and FTMO](study-011-applicability.md) · [Astra handoff](study-011-astra-handoff.md) |
| Falsifiable trading claims, sampling uncertainty, multiple testing and data-mining bias | [Aronson Study 004 and chapter progress](study-004.md) · [Quantitative methods](quant.md) · [Methodological gap assessment](study-004-gap-assessment.md) |
| Parameter optimization, walk-forward tests, performance drift and strategy retirement | [Pardo Study 005 and chapter progress](study-005.md) · [Separate methodological gap assessment](study-005-gap-assessment.md) · [QM-014](quant.md#qm-014) · [RM-011](methodology.md#rm-011) |
| Systematic strategy families, indicator math, adaptive methods and intraday source limits | [Kaufman Study 006, chapter status and strategy matrix](study-006.md) · [GoldEdge applicability assessment](study-006-applicability.md) · [TSI](indicators/oscillators.md#in-045) · [KAMA/ER](indicators/trend.md#in-004) |
| Transaction-cost analysis, implementation shortfall, impact, execution risk and CFD calibration limits | [Kissell Study 007 and chapter progress](study-007.md) · [Execution-cost matrix](study-007-cost-matrix.md) · [GoldEdge/V4 gap assessment](study-007-gap-assessment.md) · [EX-014](execution.md#ex-014) · [QM-016](quant.md#qm-016) |
| Professional methods, psychology and differences between education and evidence | [Professional register](professionals.md) · [Behavioral finance](behavior.md) |
| What already failed, what is contradictory and what remains untested | [Evidence ledger](evidence.md) · [Original LIT-002 negative record](../research/lit-002/negative.md) |
| How urgency, informed flow and venue design affect execution and price discovery | [Harris Study 001 and chapter checkpoint](study-001.md) · [Trading motives and immediacy](mechanics.md#mc-013) |
| Systematic mean reversion, momentum, carry and risk sizing | [Chan Study 002 and chapter progress](study-002.md); [Strategy catalog](strategies/README.md); [Portfolio and risk](risk.md) |
| Why market returns may exist, expected-return mechanisms, risk premia, behavior, liquidity and horizon transfer | [Ilmanen Study 008 and chapter checkpoint](study-008.md) · [Expected-return mechanism matrix](study-008-mechanism-matrix.md) · [GoldEdge applicability and FTMO path-risk assessment](study-008-applicability.md) · [QM-017](quant.md#qm-017) · [EV-019/020](evidence.md) |
| System design, forecast methods, portfolio diversification and risk paths | [Carver Study 003 and resumable chapter map](study-003.md); [Quantitative methods](quant.md); [Portfolio and risk](risk.md) |

**Retrieval convention.** Use the namespace ENC, for example ENC:ST-014 (order block), ENC:IN-031 (footprint/CVD), ENC:S02 (published FX levels). Short IDs in these modules resolve locally. A reference prefixed L2 resolves in the existing [LIT-002 collection](../research/lit-002/README.md). Search aliases in the catalog before adding a concept. A signal can share inputs with a separate risk control or an execution benchmark; their evaluation targets differ.

**Evidence metadata.** Every strategy example is E0 for standalone net efficacy unless referred to a distinct graded project artifact. Formulas are E1 within stated assumptions; conventions and practitioner stories are labeled as such. E2 claims have named studies/samples in the bibliography. New material here makes no new E3/E4/E5 claims. Modern sources are definitions or operational references only. Numbers in chart conventions are not empirically selected GoldEdge settings. The sections are independent of any active hypothesis, provider or dataset.

**Example retrieval paths.** For “imbalance” start at MC-011, then IN-031/032/033 or ST-013 depending on what was observed; check EV-006/007. For “momentum” compare ST-021 and ST-022 and consult S04 versus L2 S08–09. For “volatility” distinguish realized variance IN-020, option-implied move IN-043, option risk DV-004, sizing ST-035 and variance forecasting QM-004.
