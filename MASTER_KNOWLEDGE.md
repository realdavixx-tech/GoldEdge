# GoldEdge Master Knowledge
Last review: 2026-12-02. Read this first for relevant research, then retrieve only the supporting entries in [RESEARCH_INDEX.md](RESEARCH_INDEX.md). This is version-controlled external memory, not model retraining or execution authorization.

## Established principles
- Evidence over reputation. Separate theoretical mechanisms, practitioner opinion, published evidence and local observations. Preserve contradictions, failures and uncertainty.
- [Frozen research protocol](docs/RESEARCH.md) governs: preregistration, chronological splits, causal features, matched baselines, dependence-aware inference, multiplicity correction, economic hurdles and independent validation.
- Directional predictability is not net profitability. Costs, execution, risk and exposure must be modeled independently. Observed equity is not a guarantee against unseen intragap losses.
- Knowledge entries never approve trades. Deterministic independent risk and execution controls remain mandatory.
- Preserve all raw data privately within applicable permissions; do not publish provider data or copyrighted full texts.

## Current intelligence
| ID | Finding | Evidence / limitation |
|---|---|---|
| GE-MKT-001 | XAUUSD chosen for V1 data suitability, not superiority of trading edge | E3; four-market screen inconclusive |
| GE-MKT-002 | Weak five-minute midpoint reversal, pooled Pearson -0.02846; negative in seven years and four session groups | E3 descriptive; no significance or net returns established |
| GE-MKT-003 | Extreme quoted spreads larger in volatile observed hours | E3 retrospective association, not prospective signal |
| GE-MKT-004 | NY18 reopening proxy has elevated quoted spread tails | E3 reference-clock association, not confirmed universal schedule |
| GE-MKT-005 | London/NY overlap has relatively high fresh-quote coverage | E3 provisional schedule and feed-specific |
| GE-MKT-008 | HYP-002 reversal and continuation rejected; small midpoint effect overwhelmed by modeled costs | E3 negative discovery, not general market impossibility |
| GE-STAT-001 | Control search bias, temporal dependence and leakage | E1/E2; protocol, not strategy evidence |
| GE-STAT-002 | Control selection optimism and interpret resampled inference conditionally | E1 methods synthesis/E2 source case only; no GoldEdge edge or protocol change |
| GE-LIT-001–007 | Initial literature on intraday behavior, momentum, volatility, macro news and negative technical-rule evidence | E2 reported publications; access limitations, transfer untested |

**Education checkpoint.** [Chan Study 002](docs/encyclopedia/study-002.md) verified the owner-provided Wiley 2013 copy and selectively studied all eight high-priority chapters. Mechanisms are E1 under stated assumptions; the book reports historical examples, not current or GoldEdge profitability. No market data or experiments were accessed for the study.

**Education checkpoint.** [Carver Study 003](docs/encyclopedia/study-003.md) verified the local 2015 Harriman House publication and complete contents. Chapters 1–12 and 15 received deep, mechanism-focused study; Chapters 13–14 received the planned selective pass. Appendices B/D supplied targeted formulas; other appendices and back matter are deferred. The risk framework is not a path-dependent funded-account control. PR #77 (Chan Study 002) is merged. No market data or experiments were accessed for this reading.

**Education checkpoint.** [Aronson Study 004](docs/encyclopedia/study-004.md) verified the local Wiley 2007 title/copyright pages, ISBN and complete contents; no numbered edition is stated. High-priority Chapters 1, 3–6 and 8–9 received deep, section-led review, while Chapters 2 and 7 received selective review. A scanned PDF prevented automated extraction/OCR verification; sampled formulas, figures and tables were checked visually. The separate [methodological gap assessment](docs/encyclopedia/study-004-gap-assessment.md) distinguishes already-frozen controls from future proposals and does not change `docs/RESEARCH.md`. Aronson's 6,402-rule case is E2 in its 1980–2005 sample, not a GoldEdge result. No GoldEdge market data, backtest, reserved partition or worker was used or changed; HYP-002 and HYP-004 remain rejected and closed.

**Education checkpoint.** [Pardo Study 005](docs/encyclopedia/study-005.md) verified the local 2008 second-edition EPUB; all 14 chapters are classified, all high-priority Chapters 3 and 5–14 deeply reviewed (Ch. 9 search-algorithm implementation selective), and medium Chapters 1–2 and 4 selectively reviewed. The reflowable EPUB passed ZIP/UTF-8 extraction checks but has no printed-page map; selected Ch. 12/14 figures and tables were visually checked. Pardo's WFA, WFE, optimization-profile, PROM and MDD-multiple recommendations are critically scoped as practitioner heuristics, not universal significance or FTMO criteria. The separate [methodological gap assessment](docs/encyclopedia/study-005-gap-assessment.md) proposes improvements without changing the frozen protocol or partitions. No historical market data, reserved partition, backtest, parameter search or worker was accessed or changed; HYP-002 and HYP-004 remain rejected and closed.

**Education checkpoint.** [Ilmanen Study 008](docs/encyclopedia/study-008.md) verifies the 2011 Wiley Finance publication and complete 29-chapter contents. Chapters 6–7, 12–15, 18–22, 24 and 28 received deep section-led review; 15 medium-priority chapters were selective and Ch. 27 deferred. The book's source-reported evidence mostly ends in 2009/2010. The [REM-001–012 matrix](docs/encyclopedia/study-008-mechanism-matrix.md) differentiates risk compensation, behavior, liquidity, carry and horizon; the [applicability assessment](docs/encyclopedia/study-008-applicability.md) limits FTMO/intraday transfer. No local market data, directional results, strategy tests, reserved partitions, hypotheses, frozen protocols/costs, orders or acquisition workers were accessed or changed. All GoldEdge profitability and funded suitability claims remain unestablished.

Local findings reflect operator-supplied outputs and hash checks, not remote inspection of the local archive or SQLite. See [index](RESEARCH_INDEX.md) for evidence and attempt IDs. No E4/E5 strategy finding, no demonstrated profitable strategy, no FTMO/deployment approval.

## Evidence discipline
E0 hypothesis/unverified; E1 mathematical/theoretical; E2 published empirical; E3 GoldEdge discovery support; E4 independent out-of-sample support; E5 prospective forward support. These are provenance categories, not an automatic ladder. Tag claim type and scope; separately assess statistical support, net profitability, robustness, FTMO suitability and deployment. Mark untested/inconclusive explicitly. See [knowledge policy](docs/KNOWLEDGE_POLICY.md).

## Open questions and current gates
- EURUSD London handoff remains the leading accessible-data candidate, but acquisition and preregistration are deferred pending Dukascopy rights, three-pair discovery coverage, annual timing readiness, FTMO cost terms and power at the economic hurdle. The current expanded archive has no GBPUSD/USDJPY entries and its sampled UTC hours do not qualify the local London window through DST. Treat the signal as a price relation, not evidence of institutional behavior. M09 is supporting research. Keep the signed opening-auction design and M03 slow momentum deferred. HYP-002 and HYP-004 remain rejected. [Feasibility audit](docs/research/EURUSD_LONDON_HANDOFF_FEASIBILITY.md) · [Accessible-data decision](docs/research/ACCESSIBLE_DATA_STRATEGY_DISCOVERY.md) · [Opening-auction audit](docs/research/OPENING_AUCTION_FEASIBILITY_AUDIT.md)
- HYP-COV-001 timing gate inconclusive (GE-MKT-006): 4/7 years passed; original five-minute conditional reversal design blocked. All 250 late exits had a later same-day quote (max 39.61s); original 2015 readiness failure persists. HYP-COV-002 passed all seven annual timing gates (GE-MKT-007); 5377/5481 ready and 100% timely exit proxies. Limited feasibility only. HYP-002 completed and rejected (GE-MKT-008); neither candidate advances.
- Does any mechanism survive paired quote-side costs, latency, additional fees and adverse fills? Five-minute effect is small; longer horizons mixed. No direction or parameter chosen solely from descriptive rankings.
- DATA-QA-001 technical integrity passed; descriptive use limited; trading suitability inconclusive. Historical session and gap uncertainty persists.
- BT-001 A–E2 implemented; seven-day and 28-day continuous flat integration passed per operator. First full strategy replay completed; independent validation and broker calibration outstanding. See [current checkpoint](docs/NEXT_SESSION.md).
- Provider permission for private use operator-reported; funded use and expanded rights unverified.

## Protected data
2015–2021 discovery; 2022–2023 four walk-forward folds; 2024–2026 final sealed evaluation; 2027+ reserve, prospective only after freeze. No local reserved prices accessed per project record. Incidental public aggregate search exposure documented in LIT-001; do not claim total blindness. Screen literature before extracting period-specific findings. Preserve negative results and never recycle failed holdouts.

## Session workflow
Read master and index, consult canonical evidence, check checkpoint and registry, retrieve new sources only when needed, preregister empirical tests before outcomes, log results and update knowledge with limitations. Markdown/Git/SQLite first; defer vector search, RAG, ML and dashboard until justified.

## LIT-002 research decision · 29 November 2026

[Trading research library](docs/research/lit-002/README.md) adds 18 E2 study cards, nine candidate mechanisms and their competing explanations. The [four-market transfer assessment](docs/research/lit-002/market-transfer.md) keeps instrument selection open. On gold, the fast initial futures reaction to public releases limits the case for a later executable drift. Publication-level support for volatility forecasting, venue leadership or an immediate price jump does not establish net directional predictability.

**HYP-003 is an E0 proposal.** Audit the 2015–2021 payroll release and contemporaneous survey records before any price join. All 84 release dates are indexed. Uniform forecast provenance, power, delayed net drift and funded-account suitability are open. HYP-002 remains rejected. The [hypothesis memo](docs/research/lit-002/hyp-003.md), [negative library](docs/research/lit-002/negative.md) and [ranked backlog](docs/research/lit-002/roadmap.md) record what would stop or advance each idea.

## Independent mechanism review · 29 November 2026
[Mechanism triage 001](docs/research/MECHANISM_TRIAGE_001.md) retains payroll HYP-003 as an unregistered E0 backlog proposal (sparse event sample, provenance and delayed drift unresolved). Prioritize feasibility review of a distinct session-range breakout candidate with existing discovery quotes; no claim of profitable edge, no new HYP ID yet. General trading encyclopedia remains an independent ongoing research workstream. GE-LIT-028 and GE-LIT-029 extend the source index.

## ORB-COV-001 result
GE-MKT-009 E3 descriptive operator-reported: fixed NY 09:30–10 range, 10–11 entry clock probes, noon exit; 1800/1827 primary-ready, >99.98% entry proxies, 100% exit proxies, all seven annual gates pass. [Evidence](docs/research/ORB_COV_001.md). No return or actual fill evidence. [HYP-004 design proposal](docs/research/HYP_004_DESIGN.md) E0; HYP-003 payroll deferred, not rejected. No directional test yet.

## HYP-004 planning checkpoint
[Synthetic power assessment](docs/research/HYP_004_POWER.md) supports proceeding to implementation of a single breakout candidate, not a claim of actual power or positive returns. Moderate synthetic profile statistical pass 63.2% at $5/day and 99.6% at $7.50/day; joint gate depends heavily on costs, no intraday risk simulated. Retain $2.50/day paired hurdle, positive base/stress absolute net, single-arm 95% lower bound, no tuning. Execution qualification and final registration pending.

## General trading reference · encyclopedia edition 1

For general trading questions start with the [encyclopedia](docs/encyclopedia/README.md) or [lookup by strategy and indicator](docs/encyclopedia/catalog.md). Its 44 strategy and 45 indicator entries cover multiple asset classes, with dedicated execution, risk, derivatives, behavioral and quantitative modules. Use the [evidence ledger](docs/encyclopedia/evidence.md) to distinguish an observable pattern from a supported, tradable claim. See the [coverage matrix](docs/encyclopedia/coverage.md) for outstanding specialist topics. This reference adds no registered experiment or local trading result.

[Study 001 · Larry Harris](docs/encyclopedia/study-001.md) completed the mechanism review of all 16 high-priority chapters and recorded selective and deferred coverage. Use [order eligibility and execution measurement](docs/encyclopedia/execution.md#ex-011) to interpret price touches and measured costs. [Liquidity at size](docs/encyclopedia/mechanics.md#mc-015) and [convergence risk](docs/encyclopedia/strategies/relative.md#st-023) explain where an apparent edge can disappear. The [four-market questions](docs/encyclopedia/study-001.md#goldedge-research-implications) are E0. The [checkpoint](docs/encyclopedia/study-001.md#continuation-checkpoint) records the remaining evidence and reading gaps.

[Study 006 · Perry J. Kaufman](docs/encyclopedia/study-006.md) verifies that the available local copy is the 2005 fourth edition, not the preferred sixth. The contents were classified; relevant strategy, indicator and implementation sections were studied selectively/deeply and progress is recorded chapter by chapter. The [strategy matrix](docs/encyclopedia/study-006.md#strategy-knowledge-matrix), [KAMA/ER](docs/encyclopedia/indicators/trend.md#in-004), [TSI](docs/encyclopedia/indicators/oscillators.md#in-045) and [GoldEdge applicability assessment](docs/encyclopedia/study-006-applicability.md) expand knowledge, not local predictive evidence. The scan had no automated text/OCR extraction available. No GoldEdge market data, directional features, backtests, optimization, hypothesis, protocol or worker was accessed or changed; HYP-002 and HYP-004 remain rejected and closed. No strategy is ranked or selected.

**Education checkpoint.** [Kissell Study 007](docs/encyclopedia/study-007.md) verifies the local 2014 first publication of *The Science of Algorithmic Trading and Portfolio Management* (edition number unstated), classifies all 13 chapters and records deep section-led review for high-priority Chapters 3–5 and 7–12, with selective review of medium Chapters 1–2, 6 and 13. The [execution-cost matrix](docs/encyclopedia/study-007-cost-matrix.md) and [V4 gap assessment](docs/encyclopedia/study-007-gap-assessment.md) distinguish observed quotes, specified fees, fill-calibrated costs and scenarios. Selected PDF pages and formulas were visually checked; automated text extraction remains unverified. Institutional equity cost examples are not CFD calibration. No market outcomes, reserved data, backtests, engine changes, frozen-model changes, orders or broker experiments were made; COST-001 and its schedule are unchanged.

## HYP-004 final result and COST-001 · 30 November 2026
[HYP-004 results](docs/research/HYP_004_RESULTS.md): E3 rejected with [local evidence reconciliation](docs/research/HYP_004_RESEARCH_RECORD.md), full recovery 299464400 ticks, 1642 closed groups, base -6893.80/stress -14831.30, paired gate and risk fail; report and all seven artifact hashes verified. No retest. [COST-001](docs/research/COST_001.md) is a separate E0 provider calibration proposal: modern FTMO operational sources, size bands, fee accounting, permissions and prospective-only study; [read-only collector design](docs/research/COST_001_COLLECTOR.md). Not registered, measured or authorized for orders. Do not collect 2026 price data without explicit holdout policy review; default prospective collection in 2027. Engineering V4 remains independent.

## GoldEdge automation qualification

[Controller V1 qualification and design](docs/GOLDEDGE_AUTOMATION_V1.md) records the direct Windows CLI and operator-reported live launcher results. Deterministic replay and one read-only AI invocation passed. Actual backend model/effort are unverified in JSONL. [V2.1 offline qualification](docs/GOLDEDGE_AUTOMATION_V21.md) defines manifest, synthetic workspace, review and approval controls. OS isolation, live write execution, remote management and usage monitoring remain unqualified. See [next-session roadmap](docs/NEXT_SESSION.md).

## Education checkpoint · Study 009

The [financial machine learning study](docs/encyclopedia/study-009.md) adds event/label timing, dependence diagnostics and fold-local selection methods. [FML-001–017](docs/encyclopedia/study-009-methodology-matrix.md) gives assumptions, required inputs and applicability. The [Astra handoff](docs/encyclopedia/study-009-applicability.md) sets out the evidence needed to compare a learned overlay against a simple executable baseline. Chronological evaluation remains the governing protocol.
