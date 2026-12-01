# GoldEdge Trading Knowledge — Study 003

## Scope and status

Source: Robert Carver, *Systematic Trading: A unique new method for designing trading and investing systems*, Harriman House. Source verification is complete and the first study batch (Chapters 1–4) is recorded; Chapters 5–12 and 15 remain the high-priority queue, and Chapters 13–14 are medium-priority selective reading. This is not full-book coverage. No trading system has been implemented or evaluated for GoldEdge.

## Source verification and navigation

The local file is `Systematic Trading by Unknown.pdf`. Its visual title page (PDF p. 4) names Robert Carver and the subtitle *A unique new method for designing trading and investing systems*. The copyright page (PDF p. 5) identifies Harriman House and says first published in Great Britain in 2015. It lists hardback ISBN 9780857194459 and eBook ISBN 9780857195005. The copy states no numbered edition or printing; describe it as the 2015 publication, edition number unstated. PDF metadata gives only *Systematic Trading*.

SHA-256 at intake: `380736f086b0b54630215315c35d249acc2df0ccfe71e4c0edb2858fb9a9f74`. The 326-page PDF opens without encryption. Printed page 1 appears on PDF page 18, and printed Chapter 1 page 11 appears on PDF page 28; the verified main-text mapping is PDF page = printed page + 17. The contents pages (printed roman pp. xiii–xvi, PDF pp. 14–17) were checked both as extracted text and rendered images. The title and copyright pages were also rendered. Prose extracts coherently, with split words, ligature and punctuation errors, and occasional replacement glyphs. The bundled pypdf parser warns that full decoding of one embedded CFF Type 1 font requires fontTools. Twenty-one PDF pages return no text; the counter cannot distinguish blank leaves from graphics-only pages, so it is an extraction-quality check, not a coverage claim. Formulas, chart labels and table alignment require visual checks before relying on them.

## Complete contents and relevance classification

The complete printed contents span four parts, 15 numbered chapters, an epilogue, glossary and four appendices. Priorities reflect the requested systematic methodology and eventual short-term CFD application, not the book's quality. High-priority coverage is deep but selective by mechanism; it does not mean every example, chart or page has been processed.

| Chapter | Printed pages | Priority | Progress and focus |
|---|---:|---|---|
| 1. The Flawed Human Brain | 11–24 | High | Batch 1 complete: decision biases, objective rules, commitment, overfitting, overtrading and overbetting. |
| 2. Systematic Trading Rules | 25–48 | High | Batch 1 complete: sources of return, rule rationale, skew, leverage, liquidity, forced demand, holding horizon and achievable Sharpe claims. |
| 3. Fitting | 51–68 | High | Batch 1 complete: in-sample leakage, rolling/expanding selection, multiple testing, pooled instruments and avoiding performance-driven rule deletion. |
| 4. Portfolio Allocation | 69–90 | High | Batch 1 complete: unstable mean-variance weights, bootstrap and handcrafted alternatives, uncertainty and diversification. |
| 5. Framework Overview | 93–100 | High | Planned batch 2: separation of system modules and information flow. |
| 6. Instruments | 101–108 | High | Planned batch 2: instrument and trading-style selection, access, compatibility and observability. |
| 7. Forecasts | 109–124 | High | Planned batch 2: forecast desiderata, rule design, normalization and adaptation. |
| 8. Combined Forecasts | 125–134 | High | Planned batch 2: signal combination, weights, caps and saturation. |
| 9. Volatility targeting | 135–152 | High | Planned batch 3: portfolio risk target, account growth and return-path assumptions. |
| 10. Position Sizing | 153–164 | High | Planned batch 3: convert normalized forecast and volatility into instrument positions. |
| 11. Portfolios | 165–176 | High | Planned batch 3: instrument/subsystem weights, diversification multiplier and portfolio construction. |
| 12. Speed and Size | 177–206 | High | Planned batch 3: turnover, spread/impact, scale, capacity and cost-aware design. |
| 13. Semi-automatic Trader | 209–224 | Medium | Selective batch 4: human discretion, process, monitoring and diary where transferable. |
| 14. Asset Allocating Investor | 225–244 | Medium | Selective batch 4: retain general risk/process lessons; defer long-horizon allocation details. |
| 15. Staunch Systems Trader | 245–258 | High | Planned batch 4: professional systematic workflow, daily operations and practical controls. |

**Supplementary material.** Appendix B (trading rules, printed pp. 281–288) and Appendix D (framework details, pp. 297–300) are high-value targeted references for Chapters 7–11. Appendix C (portfolio optimization, pp. 289–296) is medium priority and will be consulted selectively. Appendix A's resource, broker and platform listings (pp. 275–280) are low priority and dated; deferred. Epilogue, glossary, acknowledgements and index are reference material and deferred unless a specific term requires them.

## Batch 1 checkpoint — Chapters 1–4

### Rules, incentives and behavioral discipline

Carver's opening examples contrast selling a winner early with delaying a loss, framing a systematic rule as a commitment device against disposition effects and discretionary “meddling.” The counter-rule, an early loss taker, behaves like a simple trend follower: cut adverse moves and retain positions while they continue to gain. Carver reports it beat his early-profit-taking variant on 27 of 31 futures in one backtest, but the complete rule is deferred to Appendix B and the result is author-reported, not independently replicated (ch. 1, pp. 13–16). His preferred system is objective, simple enough to audit and understandable enough that unexpected behavior can trigger a data or implementation check. Automation can reduce last-minute overrides but does not create confidence in a bad model; a human override channel can turn every loss into a supposed emergency. This is a practitioner argument, not proof that automation improves returns (ch. 1, pp. 17–20).

He groups design failures as overfitting, overtrading and overbetting. These interact: excessive search creates unrealistic expectations, excessive turnover raises the hurdle, and excessive leverage converts ordinary variation into intolerable account losses and manual intervention. His volatility examples annualize daily standard deviation using square-root-of-time under independent returns, then show how leverage expands daily loss tails. He explicitly warns that Gaussian tails understate extreme moves (ch. 1, pp. 19–24). GoldEdge application is E0: any future risk measure needs actual account equity paths, costs, gaps, resets and correlated exposure under an approved design; a nominal stop or variance target cannot guarantee an FTMO limit.

### Economic sources and strategy profiles

Carver's candidate sources include compensation for bearing persistent or time-varying risk premia, exposure to skew or disaster risk, leverage constraints, illiquidity, forced transactions, behavioral errors, liquidity provision and barriers to entry. These are hypotheses about why returns could exist, not interchangeable signals. A premium can be time-varying or disappear; carry may earn compensation for rare losses; liquidity provision collects small concessions while accepting adverse selection or jumps. Trend following and contrarian/relative-value trading tend to have different return paths and failure modes: the former may accept frequent losses while participating in large moves, while the latter may collect frequent small convergences and suffer when a relation breaks (ch. 2, printed pp. 30–38, 40–45).

This connects to Harris Study 001: urgent noninformational flow can create inventory pressure and a temporary concession, while informed order flow changes the common-value estimate. A chart reversal alone cannot identify which mechanism occurred. A liquidity premium paid for warehousing risk is distinct from a price forecast, and a quote is not executable depth. A forced seller may continue selling; convergence timing and funding can defeat an apparently correct valuation. Study 002 adds strategy-specific stationarity, carry accounting and fill-cost cautions. None of the three books establishes a current GoldEdge return.

Carver also states the “law of active management”: under a simplified constant-skill, independent-bet model, Sharpe grows roughly with the square root of the number of bets. It is not a license to trade faster. Skill and market opportunity can change with horizon, and serial dependence, spread, commissions, financing and market impact reduce realized returns. The book's period-specific Sharpe and futures-versus-spread-bet comparisons are author estimates/examples, not current CFD cost measurements (ch. 2, printed pp. 41–48). Short-term CFD transfer is especially uncertain until broker-side spread, execution, financing and overnight conditions are measured within permitted data.

### Fitting without mistaking search luck for an edge

The ideas-first method starts with a small economic hypothesis and a finite set of objective rules; data-first search can discover unfamiliar patterns but adds degrees of freedom. Neither is immune to selection bias: familiar literature and “good stories” also preselect ideas. A persuasive narrative is not independent evidence. Carver recommends past-only expanding or rolling out-of-sample fitting, recognizing the tension between adaptation and enough history to estimate performance. Pooling comparable instruments can add observations only when the rule is generic and units, costs, sessions and behavior are made comparable (ch. 3, printed pp. 51–57, 63–68).

Several quantities in this chapter are **Carver's stylized simulations and reported examples**, not GoldEdge results or independently reproduced evidence. For one gold-futures rule family with 90 variations, he reports a prior-year-best selection Sharpe of 0.07, random annual selection averaging 0.20 and an equal blend of the variants at 0.33. His random-return exercises illustrate that multiple testing can select apparently strong null rules and that identifying modest Sharpe differences may require long histories under the simulation assumptions. The figures depend on assumed return distributions, independence, tested families and historical setup; they are not universal sample-size requirements or proof that a live blend is profitable (ch. 3, pp. 58–65).

His own preferred process is to start with few return hypotheses, choose a small number of variations based on expected behavior/speed/correlation rather than past performance, retain them, and assign weights later. Highly redundant variants or clearly impractical cost/speed variants can be removed for those reasons. This reduces one performance-selection step but does not erase the search over ideas or variants. The GoldEdge protocol remains binding: this reading does not define a trial family or authorize data access, fitting, backtests or reopening HYP-002/HYP-004.

### Portfolio weights under estimation error

Mean-variance optimization turns expected returns, volatilities and correlations into a precise answer, but small errors in estimated returns can create unstable, concentrated weights. Carver's example compares a single-period optimizer, equal weights, an iid bootstrap of daily returns and a correlation-grouped handcrafted allocation. The cited bootstrap draws daily observations independently with replacement (100 one-year samples in one illustration); it does not preserve serial clusters or a path-dependent account trough. He argues diversification information in correlations can be more reliable than small differences in estimated Sharpe. Equal weights are reasonable only under simplifying similarity assumptions; they are not universally optimal. Bootstrap and handcrafted weights also inherit assumptions and finite samples. In particular, his handcrafting examples use full-history correlations or Sharpe estimates and he acknowledges the in-sample look-ahead; his own reported Sharpe comparisons are illustrations, not a clean GoldEdge out-of-sample finding (ch. 4, printed pp. 69–90).

For eventual FTMO use, the useful lesson is to control concentration and propagate allocation uncertainty, not to copy Carver's tables or an optimized weight set. A CFD portfolio also needs shared currency/index/metal exposures, contract point values, sizing granularity, margin, costs and simultaneous drawdown paths. Portfolio diversification reduces some idiosyncratic variation; it does not prevent correlated crisis moves, liquidity loss or a path-dependent account breach. Those details are deferred to the portfolio and risk chapters in the next batches.

### Evidence and continuation boundary

The mechanisms and practitioner framework are E1 under stated assumptions. Chapter examples, historical backtests and simulated tables are author-reported; cited empirical studies were not independently opened or replicated in this study. GoldEdge efficacy, broker transfer, FTMO suitability and deployment remain E0/unassessed. No market history, reserved data, broker workflow or experiment was accessed; no strategy was implemented or tested. HYP-002 and HYP-004 remain closed with their original results and the frozen research partitions unchanged.

**Next batch:** Chapters 5–8, emphasizing module boundaries, instruments/access, forecast normalization and signal combination.
