# Study 005 — Robert Pardo, *The Evaluation and Optimization of Trading Strategies*

## Source verification and navigation

Source D41 is the owner-provided local EPUB of Robert Pardo's *The Evaluation and Optimization of Trading Strategies*. The title page gives the title and author; the copyright/cataloging pages identify © 2008 and say it is a revised edition of *Design, Testing, and Optimization of Trading Systems* (1992). Pardo calls this the second edition in the prefatory material. The title page does not itself print an edition number. The print ISBN is 978-0-470-12801-5; the Wiley EPUB metadata identifier is 9781118045053. Wiley is the publisher. A package metadata date of 2011-01-05 is not the edition or copyright date.

The EPUB archive passes ZIP integrity (`testzip=None`), contains 144 members and 26 spine XHTML documents, decodes strictly as UTF-8 with no parse/decode errors or replacement characters, and contains 828,608 source-text/markup characters across the spine. The source EPUB SHA-256 is `42606eef2c791ef27581478d96b37f74a69648fbd44696bf82a795dc1601b558`. Its sections, tables and selected figures are present. This is a reflowable EPUB: it has no printed-page break map or page-list, so no reliable printed-page mapping can be made. References below use chapter, section, table and figure labels; no printed page is invented. Selected Chs. 12 and 14 tables/figures were visually checked against extracted text, including the performance-profile and walk-forward reports. Original book and temporary image/text extracts remain outside Git.

## Complete contents and relevance classification

| Ch. | Title | Priority | Progress and selection |
|---:|---|---|---|
| 1 | On Trading Strategies | Medium | Selective pass complete; scope, goals and terminology. Industry history deferred. |
| 2 | The Systematic Trading Edge | Medium | Selective pass complete; edge claims and rationale. Anecdotal background deferred. |
| 3 | The Trading Strategy Development Process | High | Deep pass complete; scientific/empirical development and lifecycle. |
| 4 | The Strategy Development Platform | Medium | Selective pass complete; reporting, objective functions and portfolio evaluation. Platform/vendor details deferred. |
| 5 | The Elements of Strategy Design | High | Deep pass complete; entries, exits, risk and sizing. |
| 6 | The Historical Simulation | High | Deep pass complete; fills, costs, data and simulation limitations. |
| 7 | Formulation and Specification | High | Deep pass complete; rule completeness, pseudocode and decision order. |
| 8 | Preliminary Testing | High | Deep pass complete; code/trade verification, theory checks and multi-market/multi-period screening. |
| 9 | Search and Judgment | High | Deep pass complete for search families and objective functions; algorithmic mechanics of genetic, annealing and swarm searches selective. |
| 10 | Optimization | High | Deep pass complete; degrees of freedom, objective choices, parameter profiles and stability diagnostics. |
| 11 | Walk-Forward Analysis | High | Deep pass complete; inner/outer periods, relevant-data argument, WFE and reported case study. |
| 12 | The Evaluation of Performance | High | Deep pass complete; drawdown, risk-adjusted measures, consistency and performance concentration. |
| 13 | The Many Faces of Overfitting | High | Deep pass complete; hindsight, degrees of freedom, small samples, parameter count and overscanning. |
| 14 | Trading the Strategy | High | Deep pass complete; live comparison, risk stop, market contraction and continuation/retirement decisions. |

Front matter was used to verify the edition and understand the author's positioning, not studied as a separate unit. Notes were consulted only for selected source/method checks; full notes and index are deferred. The book is not represented as fully covered beyond the chapter-level passes recorded above.

## Study synthesis

### Form a mechanism, then make the trading rule executable

Pardo's staged lifecycle runs from idea formulation and complete specification through preliminary verification, broader screening, optimization, walk-forward evaluation, live trading, monitoring and refinement (chs. 3, 7–8, 10–11, 14). The strong operational lesson is to state the input fields, when each becomes observable, calculation, state transition, order type/price, tie and gap treatment, sizing, exit and reset behavior before judging P&L. His moving-average interview example exposes how words such as “blasts through,” “big swing,” “close stop” and “a couple of grand” conceal many discretionary degrees of freedom (ch. 7, “Make a Vague Idea Precise”). Pseudocode is a useful review artifact between a causal hypothesis and code.

This specification discipline does not make the chosen hypothesis true. GoldEdge should define the information time, executable bid/ask action and competing explanation before seeing outcomes. An unexpected result is a new hypothesis with a new search-family entry, not permission to redesign and retain the same validation evidence.

### Verify the historical simulation before interpreting it

Pardo separates code verification from performance judgment (ch. 8, “Verification of Calculations and Trades”). Hand-check representative indicator values, signal state transitions, order timing and fills against a trade list/chart; test each branch and boundary. Then compare observed behavior with a prior mechanism-based expectation. A theory check can detect wrong code or a mismatch between claimed mechanism and trade behavior, but it is not permission to keep whichever “unexpected” result looks attractive after inspection.

His multi-market and multi-period test holds an initial plausible parameter set fixed across distinct markets and separated windows before detailed optimization (ch. 8, “The Multimarket and Multiperiod Test”). The useful idea is early falsification and revealing where behavior is concentrated. His example basket, correlation bands, five-to-ten market heuristic, five-year minimum and two-year segment choices are practitioner conventions for historical futures research, not universal statistical thresholds. Do not select only congenial regimes or infer independent replication from correlated markets and adjacent periods. GoldEdge's chronological partitions and precommitted folds govern instead.

Simulation realism is part of the strategy definition (chs. 5–6). Stop/market orders can slip; a touched limit is not necessarily a fill; gaps, opening/closing liquidity, size, contract rules, financing and futures rolls alter realized payoff. Model the actual CFD quote convention and contract history for XAUUSD, EURUSD or US100; a futures roll convention or exchange fill model cannot simply be transplanted. Pardo's historical examples are demonstrations, not verified present-day broker costs.

One sizing formula in Chapter 5 also needs caution. Pardo's printed “Kelly” expression and worked 55% win-rate / 1.4:1 win-to-loss example imply about 7.1% risk fraction. For the standard binary payoff with win profit `b` per unit risk, loss probability `q=1−p`, and log utility, full Kelly is `f*=p−q/b`, which is about 22.9% under those example assumptions. The source formula therefore does not match the standard binary Kelly derivation (possibly a definition/typographical issue); do not use it as a sizing recommendation. Study 003's log-utility expression and explicit assumptions are the reference, and even it is not a GoldEdge setting.

### Optimization is selection, not evidence by itself

Pardo defines the optimization space as candidate parameter sets and emphasizes that the objective/fitness function decides which candidates are kept (ch. 9, “The Objective Function”; ch. 10, “The Optimization Framework”). Net profit alone can select an isolated large win, a concentrated period, a short trade sample or an unacceptable drawdown. A sensible *descriptive* profile therefore examines the full tried region: neighborhood shape, candidate distribution, concentration, sample count, market/period behavior, and whether the apparent optimum is economically plausible.

The strongest transferable optimization advice is to minimize free parameters, include only economically meaningful ones, constrain ranges using mechanism and units, avoid gratuitously fine scans, and compare the selected candidate with the whole profile (ch. 10, “The Parameters,” “The Scan Range,” and “The Evaluation of the Optimization”). Fix parameters that lack a prior economic reason to vary. If an adaptive rule is considered, select it only inside training using a frozen method and test that *whole selection procedure* on later chronological observations. Window length, step size, objective, search algorithm, parameter ranges, instruments and post-search judgment all belong to that procedure.

Pardo's Chapter 13 proposes 90% remaining degrees of freedom and 30–50 trades as rough adequacy heuristics. His count treats raw price fields/data points and rule calculations as degrees of freedom; this is not a general time-series effective-sample or power calculation. Adjacent bars/trades may share the same episode, while a large number of trades may still be concentrated in a few regimes. GoldEdge should use its stated independent-block and power requirements, not adopt these numerical cutoffs.

Pardo's profile diagnostics—fraction of profitable variants, mean and dispersion, neighbor shape and a preference for a broad plateau—are useful red-flag screens, not calibrated tests. He calls a 20% positive-variant share “statistically significant” without a null distribution or family-wise correction; the share changes with grid spacing and candidate correlation. His “mean minus three standard deviations positive implies 95% of variants profitable” statement is not a general probability result, and a parameter grid is not a random sample from a population. Multiple optimization attempts also select on noise. Aronson's Study 004 treatment of data-mining bias and D36–D40's family-level methods are needed for inferential claims.

Search algorithms change computation, not the selection problem (ch. 9). Grid search enumerates the declared grid; step, hill-climbing, genetic, annealing and particle-swarm methods inspect a data-dependent subset. An adaptive search may inspect fewer points, but it is still chosen to exploit the observed objective surface. Log its seeds, stopping rules, attempted configurations and researcher-directed restarts; a small visited set is not proof of a small effective research family. A plausible mechanism and a small, predeclared candidate family are preferable to an elaborate search.

Pardo reviews objective measures including net profit, maximum drawdown, correlation to “perfect profit,” pessimistic return on margin (PROM), and threshold combinations (ch. 9). These describe different features; none is a universal discovery statistic. “Perfect profit” buys troughs and sells peaks and is an unattainable hindsight opportunity bound; its cumulative trend can inflate equity correlation. `Net profit / maximum drawdown` is horizon- and path-sensitive, unstable when the denominator is small, and not a sampling distribution. His annualized risk-adjusted return uses margin plus a safety-multiplied maximum drawdown as capital at risk; the safety multiple is a convention, not a tail bound.

The PROM presentation itself is internally inconsistent: the displayed formula reduces loss count by its square root, while the text definitions and worked example increase losing count by its square root. Do not silently repair or use it without checking an authoritative correction. Even the intended adjustment is a rough count-based pessimism heuristic, not dependence-aware inference for variable trade payoffs or selected parameters. Source-reported performance thresholds and measures are not promoted to GoldEdge gates.

### Walk-forward analysis: valuable simulation, limited firewall

Pardo's walk-forward test optimizes on a past window and applies the selected parameters to an immediately following unseen window; a full WFA repeats that sequence (ch. 11, “The Walk-Forward” and “The Walk-Forward Analysis”). It can estimate how a *pre-specified adaptive procedure* behaves through time and display the difference between development and subsequent performance. It is not “99% foolproof,” a cure for overfitting, or proof of future profitability. The author overstates reliability when he calls it the only reliable method or treats it as a definitive proof (preface; ch. 11, “The Purpose of the Walk-Forward Analysis”). Human redesign, repeated window choices, a changed search range or metric, incomplete costs, and nonstationarity can overfit the same WFA.

Walk-Forward Efficiency is reported as `WFE = annualized OOS P&L / annualized IS P&L` (ch. 11, “What Rate of Profit Should We Expect?”). Its ratio is undefined or unstable when IS profit is near zero, misleading when IS is negative, and can exceed 100% without establishing an edge. Row-average WFE and a ratio of pooled annualized totals are different estimators; Pardo's illustrative 30-window case reports an average near 86.6% in its table but 135% from the ratio of aggregate annualized values. Do not treat either as a portable skill score or optimize for it. In the separate 48-month example, the printed IS dates (Jan. 2000–Dec. 2003) overlap its stated OOS window (Jan.–Jun. 2003); this is an unresolved source inconsistency, likely a typographical error. It must not be copied as a valid split.

Pardo's “relevant data” argument identifies a real trade-off: longer estimation windows may improve effective sample size but include less relevant regimes; shorter windows may adapt but increase estimate variance and selection noise (ch. 11, “The Theory of Relevant Data,” “Peak Performance,” and “Statistical Rigor”). He gives examples that a two-year optimization sample may remain useful for three to six months and five years for one to two years, but supplies no general sampling model or validation for those specific lifetimes. There is no universal rolling or anchored optimum. Window length, step interval, rebalance frequency and selection metric are hyperparameters. Compare them only within training or on fresh confirmation; never choose the most favorable WFA after inspecting the same OOS paths. In overlapping or adjacent windows, reported outcomes and WFE observations are not independent replicates.

GoldEdge's frozen protocol already nests time-ordered inner parameter selection within training, keeps discovery 2015–2021, chronological walk-forward validation 2022–2023, a one-use sealed final evaluation 2024–2026, and a prospective reserve from 2027 onward. It explicitly treats an outer result as consumed if design decisions change. Preserve those boundaries. A multi-fold simulation is the evaluation of a frozen pipeline, not a license to iterate on the same OOS evidence.

### Performance, drawdown and live governance

Chapter 12 asks researchers to review return alongside maximum and typical drawdowns, losing runs, time under water, concentration by trade and period, and whether the latest segment differs from earlier segments. These distributional views can expose a few windfall trades or a deteriorating pattern that an aggregate hides. They are diagnostics, not a post-hoc right to label a losing period “hostile” and exclude it. Any regime explanation or conditional performance claim itself needs a pre-specified observable and validation.

Pardo's RAR, reward/risk ratio and Model Efficiency attempt to put profit in context (ch. 12, “Risk Adjusted Return,” “Reward to Risk Ratio,” and “Model Efficiency”). Their transparent algebra can aid descriptive comparison, but maximum drawdown is one realized historical extreme, “risk = 2 × MDD” is not a confidence guarantee, and hindsight “perfect profit” is not executable. For a path-constrained evaluation, calculate the actual marked account path and the rule-specific breach/target outcome; do not infer suitability from net profit, Sharpe, MDD or WFE.

Pardo recommends defining a strategy stop-loss (SSL) from required capital, a capital-loss ceiling and a safety multiple of historical MDD; one example uses `SSL = MDD × safety factor` (ch. 14, “Maximum Risk”). This usefully insists that a strategy needs a precommitted risk boundary. His text also permits judgmental overrides near the limit and compares equity curves to chart patterns. That is not a reproducible stop policy. GoldEdge should state hard, testable suspension rules before live or funded evaluation; if an operator can override them, governance and the override family must be explicit.

His live-monitoring guidance compares observed trading with an evaluation profile and warns against reacting to tiny trade samples, windfall wins, normal losing runs or temporary contraction (ch. 14, “Real-Time and Evaluation Performance,” “Comparing the Evaluation and Trade Profile,” and “Market Contraction”). It also recognizes structural change and competing alternatives. A principled monitor should compare pre-specified net outcomes, execution/cost diagnostics and account-path risk with uncertainty bands and minimum information requirements. No repeated daily significance peeking; a breach of a hard account limit or broken data/execution assumptions can require immediate suspension, while a statistical deterioration flag should trigger review rather than automatic reoptimization. Recalibration is justified only if the changing parameter and adaptation cadence were motivated and predeclared, selected on past information and validated as a complete procedure. Otherwise suspend/retire and pose a new hypothesis on fresh evidence.

### Cross-study synthesis and evidence status

* **Harris (Study 001):** an optimizer can locate price behavior but does not explain why it exists. Information asymmetry, immediacy demand, inventory pressure, queue competition and adverse selection suggest mechanisms and executable-cost hypotheses; a strategy must survive the participant and venue that supply the quote.
* **Chan (Study 002):** parameterizing mean reversion or statistical arbitrage cannot create stationarity. Spread construction, legging, convergence horizon, transaction costs and relationship breaks must be specified before fit. A cointegration fit or entry threshold selected in-sample is not evidence that the spread will converge.
* **Carver (Study 003):** robust forecast scaling, signal combination, volatility-adjusted exposure and diversified portfolios organize the portfolio after hypotheses are selected. Forecast weights, rebalance windows and instrument inclusion are additional selection choices; risk sizing does not repair a false signal.
* **Aronson (Study 004):** Pardo's full profile and WFA diagnostics are descriptive supplements to family-aware inference. Use predeclared nulls, the recorded family, dependence-preserving uncertainty and an economic net hurdle. GoldEdge's Holm and block-bootstrap rules stay frozen.

The formulas stated as identities are E1 within their definitions. Pardo's ranges, profitability heuristics, PROM/WFE interpretations, safety factors and claimed robustness rates are practitioner recommendations/claims, not independently replicated evidence. The 30-window S&P-futures RSI example and other book simulations are author-reported historical illustrations, not reproducible evidence for current XAUUSD, EURUSD, US100 CFDs or GoldEdge. No actual instrument outcomes were examined. Predictive validity, net profitability, robustness, FTMO suitability and deployment remain E0/unassessed by this study.

## Batch checkpoints and resume state

**Batch 1 — Chapters 1–6:** Medium Chapters 1–2 and 4 completed selectively; high Chapters 3, 5 and 6 completed deeply. Key carry-forward: complete rule and execution specification, branch-level simulation verification, realistic instrument-specific costs, and don't confuse rough trade-count or degrees-of-freedom heuristics with effective independent information.

**Batch 2 — Chapters 7–9:** High Chapters 7–8 deep and Chapter 9 deep on family search, objective functions and metric limits; advanced algorithm implementation details selective. Key carry-forward: search method and objective are part of the selection family; profile shape is diagnostic only.

**Batch 3 — Chapters 10–14:** All high-priority chapters deep. Key carry-forward: nested chronological WFA only validates the precommitted adaptive process; WFE and historical parameter plateaus do not control selection bias; maximum drawdown and live stopping require path-specific rules.

**Next step:** integrate the separately written [Study 005 methodological gap assessment](study-005-gap-assessment.md), preserve the frozen partitions and HYP-002/HYP-004 status, and use the cross-reference map below. No further book reading is required for the high-priority chapters. Medium chapters and back matter remain selective/deferred exactly as shown in the chapter map.

### Retrieval map

| Topic | Canonical entry |
|---|---|
| Parameter selection and strategy evaluation | [QM-014](quant.md#qm-014) |
| Optimization-aware inference and preserved partitions | [RM-011](methodology.md#rm-011) |
| Path-dependent drawdown controls | [RK-011](risk.md#rk-011) |
| Professional research and live trading lifecycle | [PR-016](professionals.md#pr-016) |
| Overfitting/WFA evidence caution | [EV-014](evidence.md#ev-014) |
| Source verification and modern methodological papers | [D41–D44](sources.md#d41) |
| Separate proposed improvements | [Study 005 gap assessment](study-005-gap-assessment.md) |
