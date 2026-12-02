# Study 007 — Robert Kissell, *The Science of Algorithmic Trading and Portfolio Management*

## Source verification and reading method

The matching local file is `C:\GoldEdge-Library\Books\The science of algorithmic trading and portfolio management by Kissell Robert.pdf`. The title page identifies Robert Kissell, Academic Press/Elsevier. The copyright page says first published 2014 and gives ISBN 978-0-12-401689-7. No numbered edition is stated; this study therefore records the copy as the **2014 first publication, edition number unstated**, rather than assuming an edition. PDF metadata identifies the same title/author and Elsevier creator. The 492-page, unencrypted, tagged PDF is 8,521,321 bytes; SHA-256: `F553EB2737924A9017602AA429940C3F4745C1050AE665A89D963B81BF4F1B72`. [D46](sources.md#d46)

The complete contents were visually checked. Printed main-text page p maps to PDF page p+19 at sampled locations spanning the title of Chapter 1 (p. 1/PDF 20), Chapters 2–13 (p. 47/66 through p. 429/448), Chapter 3 (p. 87/106), and the index start (p. 465/484). The 13 chapters end at p. 452/PDF 471; references begin p. 453 and the index p. 465. The mapping was consistent at the sampled points; it is not a page-by-page integrity audit.

`pdfinfo` and `pdftoppm` were available. Local text-extraction/OCR tools were unavailable, so selectable text and automated extraction quality **remain unverified** despite the tagged-PDF metadata. The title/copyright, all contents pages, and selected prose, equations, tables and figures were rendered and visually read at legible scale. Rendered pages and source files remain outside Git. Only independent notes and short formulas are retained here. Important calculations below were independently checked; source inconsistencies are explicitly preserved.

## Complete contents and relevance classification

Priority is incremental value for GoldEdge’s CFD transaction-cost and execution work, after Studies 001–006. “Deep, section-led” means the important relevant sections were studied closely; it does not claim every page was read linearly.

| Ch. | Title and printed pages | Priority | Progress and coverage |
|---:|---|---|---|
| 1 | Algorithmic Trading, 1–46 | Medium | Selective review complete: order choices, macro/micro execution decisions, HFT categories and execution analysis (pp. 23, 29–34, 39–41). General market history deferred; substantial overlap with Harris. |
| 2 | Market Microstructure, 47–86 | Medium | Selective review complete: spread-cost sources, equity venue design, volume distributions, intraday U-shapes, event days and flash-crash evidence (pp. 47, 51, 61, 67, 73, 76, 79, 83). Later market-structure history deferred; Harris is canonical for core mechanisms. |
| 3 | Algorithmic Transaction Cost Analysis, 87–128 | High | Deep, section-led review complete: cost taxonomy, shortfall, benchmarks, execution metrics, comparing algorithms and experiment design (pp. 87–127). |
| 4 | Market Impact Models, 129–162 | High | Deep, section-led review complete: temporary/permanent impact, decay, Almgren–Chriss and random-walk models, I-Star, model inputs and calibration (pp. 129–160). Ancillary derivations not needed for CFD implementation were not transcribed. |
| 5 | Estimating I-Star Model Parameters, 163–192 | High | Deep, section-led review complete: scientific workflow, 2010 equity sample, variable definitions, nonlinear fit, sensitivity, validation and timing-risk metrics (pp. 163–191). |
| 6 | Price Volatility, 193–234 | Medium | Selective review complete: return/volatility definitions, 2000–2012 equity observations, HMA/EWMA/ARCH/GARCH and HMA–VIX adjustment, plus covariance examples (pp. 193–219). Factor-model catalog (pp. 221–234) deferred; Carver and Study 006 cover general volatility/risk concepts. |
| 7 | Advanced Algorithmic Forecasting Techniques, 235–268 | High | Deep, section-led review complete: cost equations, participation/trading-rate relations, timing risk, daily/monthly volume forecasts, covariance forecasting and efficient trading frontier (pp. 235–267). Volume predictors are exchange-equity methods, not CFD evidence. |
| 8 | Algorithmic Decision Making Framework, 269–296 | High | Deep, section-led review complete: benchmark choice, investment/execution objective alignment, cost/risk goals, adaptation tactics and re-optimization triggers (pp. 269–296). |
| 9 | Portfolio Algorithms, 297–330 | High | Deep, section-led review complete: residual inventory, impact, alpha drift, timing risk, constrained multi-period schedules, quadratic/exponential optimization and adaptation (pp. 297–328). This is institutional basket optimization; single-CFD order use is conceptual. |
| 10 | Portfolio Construction, 331–360 | High | Deep, section-led review complete: transaction costs in portfolio choice, investment/trading objective consistency, cost-adjusted frontier and cost-dependent allocation (pp. 331–359). No portfolio was constructed. |
| 11 | Quantitative Portfolio Management Techniques, 361–394 | High | Deep, section-led review complete: vendor-model transparency, pre-trade estimate aggregation, size/volatility sensitivity, liquidation, cost screening and alpha capture (pp. 361–394). Source parameters/examples remain equity-specific and source-reported. |
| 12 | Cost Index and Multi-Asset Trading Costs, 395–428 | High | Deep, section-led review complete: cost-index bases/normalization, real-time imbalance index, historical simulation, impact-model identifiability and multi-asset cost differences (pp. 395–427). Index volume and impact inputs are not available from a CFD quote stream. |
| 13 | High Frequency Trading and Black Box Models, 429–452 | Medium | Selective review complete: irregular tick data, strategy families and evaluation limits (pp. 429–432, 446–451). Most venue-specific statistical-arbitrage and HFT details are outside the GoldEdge CFD execution remit and overlap earlier studies. |
| — | References, 453–464 | Selective | Bibliographic provenance checked for relevant primary sources; references were not exhaustively audited. |
| — | Index, 465–492 | Selective | Index start and page map visually checked; no exhaustive term search. |

## Principal findings

### Cost ontology and implementation shortfall

Kissell usefully separates explicit charges (commission, exchange/regulatory fees, taxes and rebates) from market-facing execution effects (spread, delay, market impact and timing uncertainty) and unfilled-order opportunity cost (Ch. 3, pp. 89–103). The categories do not all mean “execution friction”: price appreciation can be desired alpha or market drift; timing risk is uncertainty; opportunity cost is counterfactual missed exposure. These should not be added as if each were an observed fee.

Use one declared positive-is-adverse sign convention. Let s=+1 for a buy and s=−1 for a sell; q_i>0 is filled absolute quantity, Q the requested absolute quantity, Q_u=Q−Σq_i, P_i fill price, M_d decision reference, M_T a predeclared terminal mark, and F explicit cash fees. Signed price shortfall is

    IS_price = s Σ_i q_i(P_i−M_d) + s Q_u(M_T−M_d).

Total shortfall adds F once, with financing and currency-conversion cash events separately identified. For a buy filled above decision mid, or a sell filled below it, the price term is positive. Q_u=0 removes unfilled opportunity cost; its sign can otherwise be favorable or adverse.

An arrival decomposition is an accounting identity, not causal impact identification:

    IS_price = s Q(M_a−M_d)
             + s Σ_i q_i(P_i−M_a)
             + s Q_u(M_T−M_a),

where M_a is the specified arrival mark, and Q=Σq_i+Q_u. The first term is decision-to-arrival price movement; the second is fill performance relative to arrival; the third is remaining exposure at the chosen deadline. Their sum is invariant to the intermediate mark if clocks and quantities are consistent. A midpoint move between decision and arrival already prices elapsed latency; do not charge that same move again as a separate slippage fee.

The book’s worked buy example is internally reconciled: request 5,000 shares at $10; fill 4,000 at $10.50; mark the 1,000 unfilled at $11; fees $80. Shortfall is $2,000 execution + $1,000 opportunity + $80 fees = $3,080. Using arrival $10.25 instead yields $1,250 delay + $1,000 fill-vs-arrival + $750 remaining opportunity + $80 = $3,080 (Ch. 3, pp. 99–103). This is a source example, not GoldEdge market evidence.

### Spread, post-trade markouts and benchmarks

For a known aggressor side s and fill P against a contemporaneous midpoint M_0, effective spread is 2s(P−M_0). Realized spread at horizon h is 2s(P−M_h). The difference is 2s(M_h−M_0), a markout identity. These require actual fill prices, correctly aligned two-sided quotes and a fixed horizon. They do not alone isolate the order’s causal market impact; common news and selection into trading can move M_h. See existing [EX-009](execution.md#ex-009) and Harris.

VWAP is Σ p_j v_j / Σ v_j over a declared market/time window. It is a comparison benchmark only when the relevant market prints and volume are observed; it is not itself a cost or proof of best execution. Participation-weighted price and volume-rank metrics have similar dependence on complete market volume and on the chosen order population. A broker quote-tick count is not consolidated traded volume. A benchmark selected after seeing the path creates hindsight bias; define the decision price, clock, side, window and deadline first (Ch. 3, pp. 104–114; Ch. 8, pp. 272–276).

### Impact, liquidity and impact-model limits

Temporary impact is the price concession associated with urgency/liquidity demand that may decay as liquidity replenishes; permanent impact is a persistent price change attributed to information or repricing. A common illustrative decomposition is

    Impact(k) = Σ_{j≤k} f(x_j) exp[−γ(k−j)] + Σ_{j≤k} g(x_j),

where x_j is trade size at interval j and γ>0 is a decay rate. This is a model form, not a way to observe the counterfactual price path without an order. Subsequent midpoint reversal is not sufficient to label temporary impact: news, drift, inventory and other participants confound it (Ch. 4, pp. 129–141).

The source’s I-Star form is

    I*_bp = a1 (Q/ADV)^a2 σ^a3
    MI_bp = I*_bp [b1 POV^a4 + (1−b1)].

Q/ADV and POV are intended dimensionless; a1 supplies the output scale in basis points for the exact calibration convention. σ must have a fixed horizon and representation (decimal, not percent points). Q is variously described as target size or market imbalance in the book; POV definitions also differ across chapters. Coefficients are not portable across those definitions, units, instruments, execution clocks or data populations. The chapter’s historical fits use U.S. equities, actual customer orders/market prints and 2010 data; they are source-reported calibration examples, not current CFD evidence (Chs. 4–5, pp. 146–160, 166–190).

Kissell emphasizes that impact changes with order size, urgency/participation, volatility and liquidity state, and that nonlinear parameters may be weakly identified. A high in-sample fit or a visually stable parameter region does not establish prospective cost accuracy. Their synthetic market-impact exercise shows the identification problem: with a known simulated “truth” one can test an estimator, but in real trading the no-order counterfactual is unobserved (Ch. 12, pp. 410–415). Almgren et al.’s institutional equity sample found a 3/5-power temporary-impact relation over that sample/range and challenged a universal square-root law; this is a reason to compare models, not to adopt 3/5 for CFD fills [D50](sources.md#d50).

### Participation, volume forecasts and timing-risk frontier

The book distinguishes trade rate α=Q/V from participation POV=Q/(Q+V), where V excludes the order, so POV=α/(1+α). A schedule x_k allocates child quantity over intervals with Σx_k=Q. These formulas require an observable/forecast external market volume series and a defined denominator. Using realized future volume to allocate historical child fills leaks information. In OTC CFDs, broker quote activity is not a substitute for market-wide executed volume (Ch. 7, pp. 237–240).

Under the book’s stylized random-walk model, timing risk for volume-time horizon t* is

    TR_bp ≈ σ sqrt[t*/(3·250)] · 10^4,

where σ is annualized volatility as a decimal and t* is a dimensionless fraction of average daily volume-time; the 1/3 and 250 are model/horizon conventions, not universal constants. One stated schedule gives t*=(Q/ADV)·(1−POV)/POV. Dimensional check: the square-root factor is dimensionless, so multiplying by decimal σ and 10^4 yields basis points. The source does not establish that its horizon mapping or risk convention fits a 15-minute to six-hour CFD. For a basket, timing risk is modeled from residual inventory and a covariance matrix, e.g. √(r′Cr), with C scaled to the schedule horizon (Chs. 7 and 9, pp. 243–248, 300–303).

The execution frontier expresses the urgency trade-off: minimize expected market/alpha cost plus λ times execution risk. More aggressive schedules can lower exposure to future price movement while increasing modeled impact; passive schedules can reduce impact while increasing timing risk or non-completion. λ represents an investor’s risk trade-off and lacks a universal industry mapping. Best execution is conditional on the investment goal and information available at the decision, not a universal VWAP contest (Chs. 7–8, pp. 265–268, 272–296). Bertsimas–Lo and Almgren–Chriss formalize versions of this control/frontier problem under explicit market and risk assumptions [D48](sources.md#d48), [D49](sources.md#d49). Obizhaeva–Wang show why resilience and dynamic supply matter in a limit-order-book model, but that model assumes centralized order-book observability not established for a retail CFD [D51](sources.md#d51).

### Volatility and cost forecasting

The book uses volatility to scale impact and execution risk, not to claim direction. It compares a historical moving average (HMA), EWMA, ARCH/GARCH, and an HMA–VIX adjustment. In compact notation, for returns r_t:

    HMA:   v_t = (1/(n−1)) Σ_{k=1}^n r²_{t−k}
    EWMA:  v_t = (1−λ)r²_{t−1} + λv_{t−1}, 0≤λ≤1
    ARCH(p): v_t = ω + Σ_{i=1}^p α_i r²_{t−i}
    GARCH(p,q): v_t = ω + Σ α_i r²_{t−i} + Σ β_j v_{t−j}.

These estimate conditional variance; σ_t=√v_t. They require past-only returns, defined sampling and annualization, warm-up/initial state, parameter fitting and regime-aware validation. EWMA/GARCH responsiveness is not automatically better cost calibration. VIX is option-implied volatility for a particular equity index with a variance risk premium, not a generic real-time volatility input for EURUSD, XAUUSD or CFD indices (Ch. 6, pp. 194–196, 202–213).

Source-reported HMA/VIX performance compares SP500/R2000 over July 2011–June 2012. The chapter says parameters were fit over that same one-year interval and reports comparisons on it; it does not document a separate prospective holdout there. These results are therefore in-sample/source-reported, not independent evidence. The HMA–VIX ratio adjustment uses a historical average near 1.31 in that sample and should not be transplanted. The chapter’s 2000–2012 volatility/correlation figures demonstrate regime variation only in that equity universe, not present-day CFD execution behavior (Ch. 6, pp. 199–214).

### Cost estimation and empirical evidence limits

Ch. 5’s reported I-Star exercise uses a short 2010 U.S. equity sample, NYSE TAQ-style trades/quotes and customer-order observations. The book reports predictor fits and parameter estimates, but notes sample limitations, imbalance inference and outlier choices. A modified Lee–Ready/tick rule infers trade direction; it does not reveal the true parent order or latent intent. The customer sample does not observe every unfilled parent quantity, and the chapter discusses selection/survivorship concerns (pp. 166–190). Ch. 11’s broker comparison and 2011 market-impact examples are vendor/order-model comparisons, not a modern independent validation (pp. 368–380).

The source’s I-Star examples are useful for sensitivity/scenario design, not as GoldEdge cost coefficients. For example, the printed Ch. 11 illustrative model MI_bp=793·Size^0.57·σ^0.78·POV^0.52 yields 45.23 bp at Size=0.10, σ=0.40 and POV=0.20, which rounds to the printed 45.2 bp. Its stress example gives 41.14 bp at POV=1/6, consistent with 41.1; using the displayed rounded 0.167 instead gives 41.18, which rounds to 41.2. This is a small display-rounding discrepancy, not evidence about live costs. The stress multiplier 2^(0.69+0.55)=2.36 also matches the printed example (Ch. 11, pp. 368–374, 380). No coefficients were fitted or applied to GoldEdge instruments.

Kissell’s suggestion to categorize and compare similar order samples is useful, but its generic sample-size and test recipes need the dependence, selection and multiplicity controls from Aronson and Pardo. Static execution policies can sometimes be randomized on comparable parent orders. Adaptive tactics change the order path and may interfere with the counterfactual; full parent-order intent, partials, cancels and failures must remain in the sample. The book’s simple χ²/KS and “over 100 observations” guidance is not a universal design: expected-cell counts, tie behavior, dependent orders, clustering by parent/day and effective sample size matter (Ch. 3, pp. 115–127).

## Dimensional and source-integrity checks

- Price points, pips and ticks are price distances. Ticks = price distance / dated tick size; pips = price distance / symbol-specific pip size. Neither is cash until quantity and contract value are applied.
- For a linear quote-currency contract, signed cash price movement is s·Q·ΔP, with Q=lots×units-per-lot. Convert to account currency at a documented contemporaneous conversion rate. Cost per lot divides cash cost by lots; cost per transaction includes every applicable fill/charge; round trip sums entry and exit without relabeling one-side charges.
- Basis points on notional are 10,000×cash cost / absolute notional in the same currency. For an order size Q, price P, unit multiplier U, and FX rate X from quote currency to account currency, notional is |Q·U·P·X|. Never multiply a bps cost by lot count without passing through the same declared notional.
- Executable ask for a buy and bid for a sell already contain the quoted spread. Spread can be reported as a component of implementation shortfall but not added a second time to fills. Scenario widening should alter the side quote around the same midpoint once.
- Observed quote spread is not an executed fill, queue position, depth, rejected-order cost, latency distribution or realized slippage. A quote-only replay cannot claim those quantities.

The visual review found source inconsistencies that require explicit convention control:
1. Ch. 3 Eq. 3.10’s signed-quantity denominator can give an adverse sell negative bps, while the adjacent side-adjusted Eq. 3.11 is positive-is-adverse. GoldEdge’s absolute-notional denominator and explicit side convention avoid that ambiguity (pp. 105–106).
2. Ch. 4’s printed Almgren–Chriss “Cost” sign convention appears opposite to its positive-adverse buy example when Side=+1 for buy and −1 for sell (p. 143). Do not copy the sign without reconciling.
3. POV is order/(order+external volume) in Chs. 4/7, while Ch. 5 at one point uses order/external volume (pp. 148, 175, 237–239). These are different denominators, not interchangeable labels.
4. Ch. 5 Eq. 5.18 reverses the numerator sign of the preceding Ch. 3 pre-trade Z-score definition: Ch. 3 positive means actual cost beat forecast; Ch. 5 prints actual minus estimate (Ch. 3 p. 112; Ch. 5 p. 189).
5. Ch. 6 calls HMA an unbiased average of squared returns after setting mean to zero but prints denominator n−1. If zero mean is fixed, the usual second-moment estimator divides by n; n−1 belongs to estimating a sample mean. The intended convention needs clarification (pp. 204–205).
6. Ch. 3’s two-sample χ² presentation and fixed KS critical value are incomplete without pooled expected counts and sample sizes; do not reuse as generic inference recipes (pp. 123–126).

## Connections to Studies 001–006

- **Harris (001):** spread compensates liquidity provision, inventory risk and adverse selection; quoted depth and price impact are endogenous to participant incentives. Kissell formalizes execution-cost decomposition but does not make the no-order counterfactual observable. Broker CFD quotes are not exchange-wide order books.
- **Chan (002):** alpha decay makes slower execution costly; intraday order-flow/volume ideas require the actual traded-volume or book observations on which they were defined. CFD tick arrivals alone do not reproduce centralized volume imbalance.
- **Carver (003):** turnover and costs consume risk-normalized return; his futures cost examples and diversification assumptions are not CFD specifications.
- **Aronson (004) and Pardo (005):** execution model/benchmark choices are further researcher degrees of freedom. Freeze cost definitions and scenario families before strategy outcomes; report multiple plausible cost scenarios rather than selecting the one that preserves a favored result.
- **Kaufman (006):** every signal horizon and stop/exit rule interacts with spread, delay and gaps. Execution-sensitive indicator logic is a hypothesis, not a fill guarantee.

## Evidence and research-integrity status

Conceptual identities and model forms are E1 under stated assumptions. Kissell’s dated equity datasets and model comparisons are E2 source-reported and were not independently replicated. Primary papers listed under D47–D51 support general execution/impact methodology within their stated models and datasets; they do not evidence GoldEdge returns or retail CFD fill costs. GoldEdge-specific slippage, impact, fillability, FX conversion, spread tails, cost accuracy, FTMO suitability and strategy net profitability remain **unknown / E0**.

No market data, directional outcome, backtest, optimization, cost retrofit, frozen protocol, reserved partition, hypothesis, broker observation/order, active acquisition worker or engine was accessed or changed for this study. HYP-002 and HYP-004 remain rejected and closed. Current FTMO terms/specifications were not verified and no present product costs are asserted.

## Resumable checkpoint

The full contents and page mapping are recorded above. Batch A (Chs. 1–6) and Batch B (Chs. 7–13) have each received the priority-defined section-led review. High-priority coverage is complete; selective and deferred material remains explicit in the chapter table. Retrieve [the execution-cost matrix](study-007-cost-matrix.md) and [the separate V4 gap assessment](study-007-gap-assessment.md) for applied work. The original source and all temporary renders remain outside Git.
