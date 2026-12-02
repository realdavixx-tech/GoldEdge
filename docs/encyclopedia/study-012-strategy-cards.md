# Study 012 · Strategy and implementation cards

[Matrix](study-012-strategy-matrix.md) · [Book examples and independent evidence](study-012.md#published-book-result-checks) · [Transfer and costs](study-012-applicability.md). The GE-S012 IDs identify documented examples or implementation changes. The [mechanism index](STRATEGY_MECHANISM_INDEX.md) is the deduplicated list. Examples below use invented prices and charges for arithmetic only.

<a id="ge-s012-01"></a>

### GE-S012-01 · One-leg residual response

**Original.** CT Ex. 7.1, pp. 140–147, computes `x_t = GLD_t − w·GDX_t` from completed minute-bar closes and scores `z_t = (x_t − EMA_t)/sqrt(VAR_t)`. The endnote on p. 147 includes the just-completed observation in the recursion. It uses smoothing weight `2/L`, where `L` is the lookback setting, and an exponentially averaged squared gap to the updated mean for variance. Buy GLD below `−a`, short it above `a`. With exit level `b = −0.6a`, close long when `z > b` or close short when `z < −b`. The prose uses the next minute to illustrate the return increment. The strategy state can hold through multiple bars and can close and re-enter within the day. The stated trading observations are 09:30–15:59 ET, with 16:00 liquidation. The book trades GLD only. It reports returns without specifying a reproducible lot-sized execution/fee ledger or independent cost stress. [Source results](study-012.md#published-book-result-checks). Daily conditional selection is a separate overlay in [GE-S012-06](#ge-s012-06).

**Economic premise.** Portfolio or hedging demand may reprice gold miners or their ETF faster than the bullion vehicle responds. This is ambiguous because miners have operating leverage, equity beta, energy input costs and name-specific news. [Study 002](study-002.md) already documents Chan's GLD–GDX relationship break and use of oil to motivate a third leg. A common shock or a stale target quote can create the same residual. The new implementation asks whether a past-only peer residual predicts the sign and size of **the target's later move** beyond its own return and observable common factors. A convergence chart or a high return correlation cannot answer that.

**GoldEdge adaptation, E0.** GLD/GDX are absent. Testability would be conditional on a jointly qualified clock for XAUUSD–broad USD or US100–US500 in [Study 011](study-011-intermarket-matrix.md). FX peer state may be relevant within London, subject to the failed original timing gate. Assign FX signs before forming any USD state. Use an end-of-window decision and hold the fitted relationship fixed over each evaluation block or a predeclared past-only refresh. USD or broad equity neutralization estimates are attribution controls. A target-only trade retains the target's factor risk. Use a single aggressive round trip with feasible size and flat deadline. Short holds can exhaust the edge between observation and fill. Frequency depends on qualifying peer displacements, spreads and clock eligibility. Reject if a target-only return/clock model, contemporaneous common-factor adjustment, equal freshness, or delayed quote-side marking removes the increment.

```text
on completed clock t:
    snapshot target and peer using only observations available by t
    if either snapshot is stale or no eligible exit clock remains: skip
    state = target_level minus fitted peer contribution
    forecast target response using only previously fitted relationships
    compare with target-only and simple aligned peer-return baselines
    if net expected target move clears the predeclared cost/risk gate:
        enter only the target on its first eligible side quote after delay
    exit on declared reversion, time invalidation or account risk rule
```

**Example.** Use common USD prices with fitted hedge ratio 2 and residual equilibrium 0. Target mid 99.70 and peer mid 50 make residual −0.30. It can reach zero with the target unchanged and peer at 49.85. A long target at ask 99.72 then sells at bid 99.68 for a 0.04 loss before fees. If the target instead reaches 100 with peer unchanged, a bid of 99.98 gives +0.26 per unit before fees. The same residual convergence supports opposite conclusions for the target trade.

<a id="ge-s012-02"></a>

### GE-S012-02 · Price-level pair with executable hedge

**Original.** CT Ex. 3.6 pp. 63–68 uses a fitted daily spread and fixed training mean/standard deviation. A positive residual above +2 SD opens a short-spread state and exits at or below +1 SD. The long opens at or below −2 SD and exits at or above −1 SD. The published code uses the fitted beta for the **score** and equal absolute return weights for the **P&L**. The second settings comparison is described in the [result checks](study-012.md#published-book-result-checks). CJP §§3.7, 11.1–11.2 study INTC–SMH and illustrate price-level weights, one unit long/short, outer and inner bands (1 SD and 0.1 SD in the opening illustration, 2 SD outer in Fig. 11.2) with finite-horizon residual inventory risk. Figs. 11.2–11.3 are simulations. The authors fit the displayed INTC/SMH coefficients on the same day shown.

**Economics and identification.** Linked cash flows or arbitrageurs create a plausible common stochastic trend. Temporary forced pressure, an inventory imbalance or slow information can displace relative prices. A change to cash flows, rate sensitivity, product definition or technology weight can instead change their fair relation permanently. Two I(1) price series are cointegrated if a nontrivial fixed combination is I(0). Positive return correlation and a stationary series of *return differences* are insufficient. Fit `P_A = α + βP_B + e` using only the preceding formation segment, or use matched log levels if the economic hypothesis is an elasticity. Use residual-appropriate Engle–Granger critical values with declared deterministic terms and lag policy. Regressions may be asymmetric, so fix the normalization in advance. A high correlation, a standard ADF p-value on a fitted residual, or a full-history fit can misstate confidence. Evaluate stability, sign and scale of beta, sample alignment, expected funding and pre-specified treatment of breaks. Re-estimation while open changes the target and incurs rehedging costs. A fast rolling mean can mechanically chase price and shrink the measured gap.

**P&L and sizing.** For a level residual with `β > 0`, long one normalized unit of A and short `β` of B. Define `x_buy(t) = ask_A(t) − β·bid_B(t)` and `x_sell(t) = bid_A(t) − β·ask_B(t)`. Under simultaneous quotes and common units, long-pair gross execution P&L is `x_sell(exit) − x_buy(entry)` and the short formula reverses the order of the bid/ask combinations. Actual legs use individual later fills, with own delays and conversions. In contract units `P&L = Σ q_i·M_i·(P_i,out − P_i,in)·FX_i` for constant account conversion in this expression, signed contracts `q_i`, cash multiplier `M_i` and conversion `FX_i`; when currency cash flows occur with different rates, follow the frozen cash flow and marking convention. Gross is the sum of absolute converted notionals. A log-level beta is an elasticity. A local hedge translates to `q_B/q_A ≈ −β·(M_A FX_A P_A)/(M_B FX_B P_B)` for comparable converted sensitivities, with rates/FX exposures explicitly tracked. Lots, residual USD and double spread costs rarely match the stylized model. No guaranteed atomic open or exit.

**Scope and falsification.** Equity index relative pricing is a plausible sector-vs-broad-market question if US500 coverage exists. London EURUSD–GBPUSD can express EUR/GBP relative exposure or currency-specific trends, so shared USD is a hypothesis about exposure, not a reason for a fixed equilibrium. Gold and FX have an exposure story without a fixed economic relationship. Relevance is lower than a one-leg response. Hold until economic convergence, explicit risk/invalidity, or time limit. No assumption of continuous overnight holding. Compare against same-clock fixed-beta residual, standardized relative return, and matched-gross one-leg and flat baselines. Drop if economically signed convergence vanishes out of formation, the hedge benefit disappears after costs or factor controls, or a partial fill/gap can breach account controls. Avoid adding exposure into a widening gap to force convergence.

```text
freeze hedge and residual scale from completed formation only
for each eligible synchronized decision:
    mark all open or partially filled legs on liquidation sides
    if flat and directional residual forecast clears round-trip and legging gates:
        open legs using declared arrival, sizing and failure policy
        if one leg cannot fill: apply bounded exposure/close policy
    if holding and executable take-profit, invalidity or deadline occurs:
        liquidate each leg using its own arrival and executable side
    record convergence, target/peer attribution, gross and worst observed equity
```

**Example.** Buy one A at 99.72 and short two B at a bid of 49.98. Open gross notional is 199.68 in the common currency. Later A bid 99.68 and B ask 49.87 give `−0.04 + 2·0.11 = +0.18` before commissions and slippage, even though A falls. At entry mids 99.70/50.00 and exit mids 99.70/49.85, marked-mid convergence is +0.30. Crossing both sides on both legs consumes 0.12. If remaining charges total 0.20 the pair loses 0.02. A second-leg delay can also erase the return. A pair spread on midpoints cannot stand in for risk or execution. The present [readiness assessment](study-012-applicability.md) documents the additional replay dependency.

<a id="ge-s012-03"></a>

### GE-S012-03 · Which instrument adjusts to equilibrium

**Original.** CJP §11.4.1 pp. 284–285 and Eqs. 11.5–11.6 define `α_t = a0 + a′ log Y_t` and `dY_k/Y_k = δ_k α_t dt + Σ_l σ_kl dW_l`. With `Ω = σσ′`, `κ = −a′δ > 0` and `A = diag(a)`, the factor follows `dα = κ(θ−α)dt + a′σ dW`, with `θ = −Tr(AΩ)/(2κ)`. The Ito correction in log returns matters. Which assets enter the factor (vector `a`) and which respond (vector `δ`) are different decisions. §§11.4.2–11.4.4 add a utility and hedging term with simulated P&L and idealized trading. Their three-asset example has nonzero factor weights for assets 1 and 3, nonzero response coefficients for 1 and 2. A zero direct response does not imply zero covariance or no utility-hedge demand. Nothing here establishes a new empirical edge.

**GoldEdge adaptation, E0.** In completed intervals, fit separate error-correction slopes `r_i(t,t+h) = c_i + λ_i e_t + γ_i′X_t + ε_i`, where `e_t` is a fixed pre-fit level spread, `X_t` includes past own/peer returns and shared-factor controls, and the horizon starts strictly after decision and latency. For a log residual `e=p_A−βp_B−c`, under a simple no-extra-lag expectation, the error correction in the residual is `(λ_A−βλ_B)e`. Estimate robust stability across formation windows and blocks. If the responding leg is economically different from the one defining the shock, explain why. The intended A/B quotes give past residuals. Macro or rate explanations need external sources. No need to fit a portfolio HJB. Compare this richer attribution with the simple residual and target-only models, using same opportunity set, exposure and costs. Discard if the lead leg flips on freshness correction, residual improvement comes from only the untraded leg, or the net increment vanishes under the frozen execution scenario.

**Example.** Suppose a positive residual and `λ_A = 0, λ_B = +0.1, β = 1`. The next residual increment in conditional expectation is `−0.1e` and B is the naturally signed responding leg. If `e=0.01` log units, the next log return attributed to correction is +0.001 for B and 0 for A. A short in A has no correction to capture.

```text
freeze the residual and the horizon before scoring either leg
fit both target responses on the same past eligible clocks and factor controls
compare signed executable increments separately to each own-price baseline
permit a pair comparison only if the exposure hedge has an economic role
preserve the chosen target and comparison when moving out of formation
```

<a id="ge-s012-04"></a>

### GE-S012-04 · Cost- and deadline-aware reversion

**Original.** CJP §§11.2–11.3, pp. 274–283, distinguish a finite band simulation from an infinite-horizon, discounted single round trip with constant cost `c` each way. For OU state `dx = κ(θ−x)dt + σdW`, a long's exit value is `H(x)=sup_τ E_x[exp(−ρτ)(x_τ−c)]`. Flat entry value is the supremum of discounted `H(x_τ)−x_τ−c`. Shorts use negated proceeds and the two-sided entry chooses between each branch and waiting. The exit and entry thresholds solve different stopping problems. CT pp. 169–174 offers a half-life, target price and opposite-signal exits. The [Leung–Li result](https://arxiv.org/abs/1411.5062) adds a bounded entry interval under its own stop and cost assumptions. All depend on a maintained equilibrium and friction model.

**Adaptation, E0.** For regular observations `x_{t+1} = a + φ x_t + ε`, use `θ = a/(1−φ)`, `κ = −log(φ)/Δ` and half-life `Δ log(2)/[−log(φ)]` only for `0 < φ < 1` under the OU interpretation. If regressing differences, `φ=1+b`, so Chan's small-step expression `−Δ log(2)/b` approximates the exact half-life when `b` is near zero from below. Near `φ=1` estimation error explodes. Nonpositive `φ` may alternate around its mean, and explosive or oscillatory behavior should not be summarized with this OU clock. Use confidence/stability and time left before forced exit. For long residual position and horizon `h`, the model's expected gross movement in units of `x` is `(θ−x)(1−exp(−κh))`. The held-position decision uses expected remaining move and future exit economics. Do not charge sunk entry costs again. Book immediate liquidation marks for the equity path. Skip if no qualified later exit, materially unstable equilibrium, expensive or stale quotes, or conditional net reward inadequate relative to the potential adverse path. Reversion speed is a diagnostic. No doubling down and no model-based exemption from account stops.

```text
fit and validate the reversion clock on past completed observations
compute signed expected move to a fixed horizon within the flat deadline
if flat and expected move does not cover both execution sides and stress: stay flat
if open: compare liquidation now with remaining net opportunity at eligible exits
exit via declared economic, risk or time rule, using the next eligible side quote
compare with same entries and fixed-horizon exit, and same clock with no cost gate
```

**Example.** At equilibrium 0, state −0.40 and `φ = 0.8` per completed bar, three-bar expectation is −0.2048 so expected gross gain is 0.1952. The exact half-life is about 3.106 bars. If a hypothetical round-trip cost is 0.22, skip on this forecast. More time would improve the OU expectation but could worsen the real tail or violate the deadline. Reject if the net improvement over matched fixed exits is unstable, disappears after the same opportunity or risk treatment, or relies on recovery after the account would already have breached.

<a id="ge-s012-05"></a>

### GE-S012-05 · Formation and execution clock in short reversal

**Original.** CT pp. 72–77 Ex. 3.7 uses US stock returns from close to close. The MATLAB weight uses the negative stock-minus-cross-sectional mean return divided by the count of finite current closes. Positions without a valid current or lagged close receive zero weight. Aggregate lagged weights times the next period stock returns, and deduct 5 bp times the sum of absolute changes in weights in the cost variant. Portfolio gross varies with return dispersion. Ex. 3.8 changes the series to opening prices throughout. This changes which move defines the signal as well as which price is paid. [Evidence and cost erosion](study-012.md#published-book-result-checks). Forced equity inventory flow can create temporary concessions, but spread bounce, broad factor events and opposite movement at other clocks can explain the same daily result.

**Transfer.** Compare price-to-price formation and the first actually attainable quote on the same fixed clock. A later source timestamp is distinct from legal decision time. If a source jump occurs together with a wider spread, insist on executable target movement after normalization. A single-instrument aggressive fade is a different implementation from a broad stock cross-section. It overlaps [Carver 26/27](study-010-strategy-cards.md#ge-s010-26) and the existing [reversal boundary](../HYP_002_RESULTS.md). Source open-to-open exposures include overnight risk and point-in-time stock membership unavailable in GoldEdge. Any independent intraday idea requires an independent economic origin and fresh authorization. Use entered-period absolute excursion and matched-clock no-fade, next-side latency, unconditional directional, and signal-only baselines. Kill if the rebound comes only from the crossed spread, if it only occurs at the signal's forming print, or if news/flow states produce persistent adverse jumps. Treat observation windows as clock definitions, not tunable settings.

<a id="ge-s012-06"></a>

### GE-S012-06 · Conditional parameter selection

CT Ex. 7.1 pp. 140–147 uses the residual score from [GE-S012-01](#ge-s012-01). The published grid has 5 hedge weights (2, 2.5, 3, 3.5, 4), 10 thresholds (0.2, 0.3, 0.4, 0.5, 0.7, 1, 1.25, 1.5, 2, 5), and 8 windows (30, 60, 90, 120, 180, 240, 360, 720 minutes). PDF p. 164 visually disambiguates 2 and 5. An after-close model scores parameter vectors and next-day strategy P&L and selects the highest forecast. Parameter combinations share the day's market data and label period. The source lists eight indicator inputs yet prose visually enumerates seven named indicator categories. The proprietary service pipeline and full feature configuration are not reconstructible here. Quote-only transfer loses volume-dependent features. Keep the candidate-generation and state-selection folds separate, group all sibling rows by day and evaluate vs a single fixed core with defensive state gate and equivalent risk. Label after costs and openings. Kill if selection advantage disappears with chronological splits or simpler gating. Useful only when the base mechanism already deserves evaluation. Study 009 owns the chronology and multiplicity treatment. The overlay supplies no independent alpha.

<a id="ge-s012-07"></a>

### GE-S012-07 · Repeating institutional calendars

CT Ex. 7.6 pp. 175–179 ranks small-cap prior-year returns and holds loser minus winner deciles January, half weight per side, subtracting two assumed one-way fees. Tax-loss selling followed by removal of supply is distinct from a generic calendar label. Ex. 7.7 pp. 179–185 buys leaders and shorts laggards based on returns in the same calendar month twelve months prior, holding the next corresponding month with unit absolute weight normalization. Recurring flows, liquidity and attention are competing explanations. Historical examples and Heston–Sadka counterpoint are in the [source audit](study-012.md#independent-evidence). Point-in-time wide stock universe, annual/monthly observations, close availability and borrow costs rule out direct transfer. A clock created by a benchmark fix is a different concrete event. Keep [GE-S011-07](study-011-strategy-cards.md#ge-s011-07) and [GE-S011-08](study-011-strategy-cards.md#ge-s011-08) for identifiable fixing/hedging, with placebo dates and time shifts. If the prediction lacks observable pressure or the out-of-event baseline performs similarly, the calendar label contributes little.

<a id="ge-s012-08"></a>

### GE-S012-08 · Short alpha and true queue pressure

**Original.** CJP §§10.4.1–10.4.2 pp. 266–271 distinguish immediate adverse jumps at fills from a decaying expected drift after signed market orders. A simplified representation is `dS = α dt + σ dW + J dN` with signed event jumps in the mid and `dα = −κ α dt + dL` for signed order-flow shocks. This is an explanatory schematic, with exact book dynamics depending on order type/fill response. CJP §12.2 pp. 295–303 computes `I=(V_bid−V_ask)/(V_bid+V_ask)` with contemporaneously posted sizes at the declared depth, then conditions market-order arrival and price jumps on state. §12.4 is passive liquidation with controlled posting and terminal penalty. Model calibration needs true event ordering and quoted depth, signed trade/event type and size. Passive implementations also need fill/queue, fees and a latency model. A high positive `I` may predict upward next-mid movement. A positive but decaying drift can still predict continuation while it lasts. A positive contemporaneous association may reflect the same event that already moved price. [Independent empirical tests](study-012.md#independent-evidence).

**Boundary.** Small aggressive CFD positions can use spread/quote-activity features as observable state or execution eligibility, with timestamps and delay. They cannot reconstruct true `I`, participant inventory, trade sign or flow. Quote-driven continuation or partial reversal must make its own price prediction with an own-return-only benchmark at the same time and costs. Remove the feature if nothing remains after spread/freshness/broker quote effects. No passive strategy priority. See [EV-006](evidence.md) and [Study 001](study-001.md).

<a id="ge-s012-09"></a>

### GE-S012-09 · Execution controls for a required order

CJP chs. 6–9, particularly §§6.2–6.3, 7.2–7.3 and §9.1, separate liquidity cost paid during execution from the effect on future reference prices. In a simple sell model the transaction price is the prevailing reference minus an own-trading-rate concession; the future reference can decline with cumulative sales. An already mandated trade is the optimization input. Expected benchmark shortfall or inventory risk is the objective. Exact venue impact/volume state requires signed or total traded volume, orders and executions, and passive routing needs queue/fill evidence. A CFD adaptation uses aggressive quote-side delay, session spread gates and expiry of the *existing* alpha, not parameterized institutional impact. Compare with simple immediate eligible fills at matched size/decision time. Reject an improvement that merely postpones entry selectively, ignores missed trades or implicitly assumes touch fills. Keep this under [Study 007](study-007.md) and the frozen model.

<a id="ge-s012-10"></a>

### GE-S012-10 · Simple directional alternatives and factor residuals

CT ch. 7 pp. 134–136, 160–169 discusses trend/reversal and factor models/PCA. Rank or regress past completed returns to strip a declared common factor, but a residual formed from returns can still have cumulative drift. PCA eigenweights changing with a small correlated universe can silently change style and exposure. CT Ex. 7.4 and Avellaneda–Lee have very different panels and implementations. A broad return factor or target's own trend can be a better baseline than the fitted residual. For breakout, momentum acceleration and normalized trend, use [Carver 17–23](study-010-strategy-cards.md#ge-s010-17) and [ST-021/ST-022](strategies/relative.md#st-021). Entry on completed past strength and exit after an adverse change or fixed horizon is a shared momentum family; adding a volatility denominator changes risk/eligibility and does not add a counterparty or return source. Reject a directional improvement that reproduces broad USD/equity beta or fails with matched time and risk, and separate regime sizing from forecast sign.
