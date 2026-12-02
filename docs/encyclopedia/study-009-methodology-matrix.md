# Study 009 · Financial machine learning methodology matrix

Use stable ENC:FML IDs. Page numbers are hardcover section starts or ranges from Wiley's contents. Section numbers locate the local EPUB. E1 denotes math or methodology under assumptions. E2 denotes a named published empirical result in its source setting. Transfer to GoldEdge forecasting, economics and account outcomes is E0. Adoption priorities refer to knowledge or future use, subject to the frozen protocol. [Source notes](study-009.md#source-and-navigation)

| ID and method | D61 location | Principal problem and inputs | Complexity and main risk | Adoption and FTMO relevance |
|---|---|---|---|---|
| [FML-001](#fml-001) Activity bars and CUSUM | §§2.3–2.5, pp. 25–39 | Sample quotes or trades at causal endpoints | Low for a linear scan. Feed activity and sampling selection | Conditional tool. Preserve real account clock. |
| [FML-002](#fml-002) First-hit labeling | §§3.2–3.5, pp. 43–48 | Executable response with stops, targets and timeouts | Medium to high with dense tick windows. Unresolved order and gap assumptions | Conditional tool. Essential knowledge about target timing. |
| [FML-003](#fml-003) Meta-labeling | §§3.6–3.9, pp. 50–54 | Decide whether to act on a given side | Medium. Primary fit leakage, cost omission, sparse opportunities | Conditional on a viable base and incremental net value. |
| [FML-004](#fml-004) Uniqueness and sequential bootstrap | §§4.2–4.8, pp. 59–71, §6.3 | Control redundancy in labels and training resamples | Medium to high. Dense interval matrix and dependent labels | Essential overlap knowledge. Optional future sampling infrastructure. |
| [FML-005](#fml-005) Fractional differencing | §§5.4–5.6, pp. 77–84 | Transform a causal level series while retaining low-frequency variation | Medium. Searched order and truncation can overfit | Conditional and low priority. No direct account relevance. |
| [FML-006](#fml-006) Purging and embargo | §7.4, pp. 105–108 | Remove label overlap and nearby post-test train data | Medium. Needs actual label intervals and feature memory | Essential research knowledge. Protects validation of account decisions. |
| [FML-007](#fml-007) Importance and nested search | §§8.3–8.6, 9.2–9.4, pp. 114–134 | Identify incremental features and select a fitted procedure | Medium to high with repeated fits. Correlated inputs and score reuse | Essential selection discipline. Conditional importance diagnostics. |
| [FML-008](#fml-008) CPCV | §§12.2–12.5, pp. 161–166 | Examine sensitivity across alternative training compositions | High. Combinatorial fits and shared dates | Optional discovery diagnostic. Unnecessary as a replacement for chronological evaluation. |
| [FML-009](#fml-009) CSCV/PBO | §11.6, p. 155 onward, D43 | Measure rank deterioration of historical winners | Medium. Requires full synchronized candidate panel | Optional selection diagnostic. No challenge probability implied. |
| [FML-010](#fml-010) PSR/DSR and runs | §§14.5–14.8, pp. 199–206, D44 | Adjust a Sharpe comparison for uncertainty and trial selection | Low arithmetic cost. Independent-trial and moment assumptions | Optional diagnostic. Keep account barriers separate. |
| [FML-011](#fml-011) Synthetic path analysis | §§13.3–13.7, pp. 170–192 | Isolate sensitivity to assumed dynamics and execution | Variable. Fit and simulator misspecification | Conditional stress tool. Synthetic evidence only. |
| [FML-012](#fml-012) Calibration and bet sizing | §§10.2–10.5, pp. 141–144, §15.3 p. 213 | Map forecast to decision under unequal payoffs | Medium. Calibration drift, lot rounding and coupled positions | Conditional tool after net edge and independent risk limits. |
| [FML-013](#fml-013) Break detection | §§17.2–17.4, pp. 249–259 | Identify parameter change or statistically explosive behavior | Linear scan to costly window grids. False alarms and delayed detection | Potential future monitoring. Context for suspending, no automatic retune. |
| [FML-014](#fml-014) Entropy | §§18.2–18.5, pp. 263–270 | Describe concentration and sequential regularity | Low to medium. Encoding, finite sample bias and nonstationarity | Conditional state descriptor. Compare against simple regime measures. |
| [FML-015](#fml-015) Microstructure inputs | §§19.3–19.7, pp. 282–295 | Estimate spread, activity, impact or order-flow toxicity | Varies. Feed semantics and causal identification | Essential observability knowledge. Trade/volume/depth models unsupported by quote-only feed. |
| [FML-016](#fml-016) Vectorization and batching | §§20.2–20.6, pp. 303–315 | Process long quote and event streams | Low to medium. Memory replication and boundary errors | Potential future infrastructure after profiling. |
| [FML-017](#fml-017) Hierarchical risk parity | §§16.3–16.6, pp. 222–234 | Mitigate unstable covariance inversion in allocation | Medium. Clustering choices and limited observations | Unnecessary now. Evaluate correlated account tails before allocating among qualified sleeves. |

<a id="fml-001"></a>

### FML-001 · Event and activity clocks

For increment eₜ = xₜ − Eₜ₋₁[xₜ], update S⁺ = max(0,S⁺+eₜ) and S⁻ = min(0,S⁻+eₜ). Emit at an upper or lower crossing of the preknown positive threshold h, then reset the crossed accumulator. Freeze equality convention, restart behavior after gaps and the threshold estimation clock. A threshold of 4 and increments +2,+3 emit on the second observation under strict crossing. Transaction bars need actual trade prints. Quantity bars need sizes and notional bars additionally require trade prices, units and currency convention. Imbalance and run bars also require defensible side classification and past-only expected activity. Quote-event bars are an explicitly different sampling scheme. Compare matched clocks, effective coverage and seasonal baselines. Event times may change which opportunities are evaluated. Preserve calendar timestamps for exposure and loss limits. E1 method, predictive value unresolved.

<a id="fml-002"></a>

### FML-002 · First-hit label and executable target

Store decision d, entry e and outcome end u separately. Choose a past-only volatility scale σ and fixed positive multiples a,b before the event. For proposed side s, observe liquidation return rₛ(t) on the compatible quote side with declared price reference and cost treatment. Let u be the earliest eligible hit of rₛ(t) ≥ aσ, rₛ(t) ≤ −bσ, or time limit T. Record hit type and executable net value separately. For a long, entry uses ask and liquidation uses bid, with opposite sides for a short. Reconcile elapsed holding time, spread already embedded, commissions, slippage and timeout fill separately. Missing exit quote, discontinuity and simultaneous candidates need explicit rules. Mark the label unresolved where the replay cannot identify it. A simple fixed-time executable return is the comparator when barrier path information adds little. E1 construction. Worst-case scanning is proportional to the sum of outcome-window ticks.

<a id="fml-003"></a>

### FML-003 · Meta-labeling as an incremental decision

Given primary side s ∈ {−1,+1}, define a secondary take/pass target such as 1{net payoff of side s clears a prespecified hurdle}. Generate fitted primary sides from earlier-only cross-fitted predictions within training. Fix secondary features to those known at decision and apply both stages as a single frozen procedure. Compare against taking all eligible primary trades and a simple gate with comparable turnover and exposure. Use paired account-clock net differences across all common opportunities, including passes, and separately inspect downside coverage. Class imbalance or a higher F1 score can hide missed large wins or expensive losses. A probability of positive payoff leaves magnitude unspecified. E1 decision structure, source motivation rather than demonstrated incremental post-cost edge.

<a id="fml-004"></a>

### FML-004 · Overlap, uniqueness and resampling

Let Iₜᵢ indicate that increment t contributes to label i and cₜ = ΣᵢIₜᵢ. Average uniqueness uᵢ = mean over its increments of 1/cₜ. If A uses increments 1,2 and B uses 2,3 then each has uniqueness .75. Compute c with interval endpoints and a prefix sum on aligned uniform increments. In sequential bootstrap, each draw uses probabilities proportional to candidate mean 1/(cₜ⁽selected⁾+1) over that candidate's increments. Update selected counts after sampling with replacement. Duplicate selections count in c. Training-only weights may also distribute signed log increments across concurrent labels before taking the absolute attributed sum, or apply time/class weights. These weights change the fitted loss and may alter probability calibration. Fold-local concurrency and resolved labels are required. Exact sequential draws can be costly because candidate scores change each step. Nonoverlapping events or coarser clock are useful sensitivity checks. E1 calculation. Sequential bootstrap reduces direct reuse and leaves serial dependence, market regimes and common shocks intact. It serves a different purpose than synchronized block bootstrap for inference.

<a id="fml-005"></a>

### FML-005 · Fractional differencing

For the backshift B, x′ₜ = (1−B)^d xₜ, with w₀=1 and wₖ=−wₖ₋₁(d−k+1)/k. At d=.5 the first three weights are 1, −.5, −.125. Use a past-only convolution with a fixed maximum lag or documented weight threshold and a full warm-up. O(TL) direct operations for T rows and L weights. Define missing-data handling without retroactive imputation. Fit d, truncation and test specification entirely inside training. Compare ordinary differences and economically defined spreads. A finite convolution can leave stochastic trend and ADF rejection can reflect the search or a temporary regime. E1 operator, book's futures illustration has its own sample. [D64](sources.md#d64) · [Study 002](study-002.md)

<a id="fml-006"></a>

### FML-006 · Information overlap and fold boundaries

For outcome intervals represented by (e,u], shared increments exist when max(eᵢ,eⱼ) < min(uᵢ,uⱼ). If both labels reuse boundary price observations, use conservative closed interval logic or explicitly track the raw observations. The book uses closed intervals. Remove train intervals overlapping any test interval, including enclosing cases. For general two-sided CV, add the declared post-test embargo per contiguous test block, then audit transitive feature dependencies. For chronological deployment, admit only train labels fully available by the first prediction's fit cutoff. Merge sorted test intervals and check train candidates by endpoint search or a sweep. A shared, genuinely available pre-entry history need not be discarded from a chronological feature warm-up. Future-fitted coefficients and weights are forbidden. Purging and embargo never imply IID observations or confer permission to access another partition. E1 boundary logic. [RM-012](methodology.md#rm-012)

<a id="fml-007"></a>

### FML-007 · Importance and nested model selection

Impurity importance sums training split gains and can favor features offering many split points. Permutation importance compares held-out loss after a chosen perturbation to original loss. Correlation may mask substitutes or make independent shuffles unrealistic. Single-feature importance refits using only one feature and measures standalone predictive content while missing interactions. Group ablation refits without a prespecified group. Conditional permutation needs a credible conditional distribution and estimates importance under that distribution. For time series, preserve relevant cross-instrument structure and temporal dependence or prefer refitted ablation. PCA can decorrelate linear components under its fitting sample and obscure economic meaning. Feature ranking, scaling, imputation, model/target choices and calibration are inner-loop operations. In outer scoring evaluate the full selection rule once. Log random and grid candidates alike. Use proper forecast scores such as log loss for probabilities and a separate economic score. Compute cost scales with folds × trials × refits. E1 methodology plus source-specific simulation and empirical observations. [D62](sources.md#d62) · [D65](sources.md#d65)

<a id="fml-008"></a>

### FML-008 · Combinatorial purged cross-validation

Choose N chronological groups and k test groups per split with 1 ≤ k < N. Fit C(N,k) splits. Each group appears in C(N−1,k−1) test splits, which gives that many complete paths if contributions are allocated exactly once per group/path. N=6,k=2 gives 15 fits and five paths. Reassembly requires a deterministic map and valid state across seams. Independently stitched trade returns can violate position, margin or account continuity. Report sensitivity to fit composition and keep fold/train differences visible. Scoring an early test group with later training observations makes this a historical stress of model composition. Use chronological confirmation for intended deployment and assess statistical dependence on actual market dates. E1 count and design, no independent replications added.

<a id="fml-009"></a>

### FML-009 · CSCV probability of backtest overfitting

For each equal-size complementary partition of a synchronized panel of all tried strategies, select the in-sample winner and measure its relative out-of-sample rank. With rank r from worst=1 to best=M, a common rescaling is ω=r/(M+1). The logit is ln(ω/(1−ω)). Count nonpositive logits under the declared rank/tie convention. The estimate conditions on the candidate panel, ranking metric, sample and splits. It cannot infer unrecorded trials, eliminate look-ahead inside candidate construction or extrapolate to new regimes. Compare against chronological selection and paired block inference. E1 formula, source results in D43. [Study 005](study-005.md) · [D43](sources.md#d43)

<a id="fml-010"></a>

### FML-010 · Probabilistic and deflated Sharpe

For per-period Sharpe estimate S, reference S*, T aligned returns, skew γ₃ and ordinary kurtosis γ₄, PSR ≈ Φ((S−S*)√(T−1)/√(1−γ₃S+(γ₄−1)S²/4)). DSR uses an elevated S* based on the approximate expected maximum under the null across effective independent trials. Using cross-trial standard deviation σ_S and Euler's constant γ, the zero-mean reference is σ_S[(1−γ)Φ⁻¹(1−1/N)+γΦ⁻¹(1−1/(Ne))] for N>1 where the extreme-value approximation is reasonable. A single prespecified trial uses a declared benchmark. Estimated trial dependence, heavy tails, autocorrelation, regime drift and unstable moments limit the approximation. Use aligned return frequency and a declared cash/benchmark treatment. An ad hoc effective T cannot repair all dependence. Retain the frozen familywise test of paired net returns and account drawdown reporting. Track concentration of gains/losses and time underwater separately. E1 approximation under assumptions. [D44](sources.md#d44) · [Study 004](study-004.md)

<a id="fml-011"></a>

### FML-011 · Synthetic exits and stress

A stylized step is xₜ = μ + φ(xₜ₋₁−μ)+σεₜ, with iid standardized innovation, |φ|<1 for stationarity and half-life ln(.5)/ln(φ) for 0<φ<1. Simulate paths conditional on initial state, stop/target/time rules and explicit execution assumptions. The book compares rule surfaces across equilibrium, half-life and innovation scale settings. Complexity grows with paths, steps and candidate rules. A first-hit optimum is conditional on those dynamics. Plain OU omits adverse execution, jumps and cross-asset feedback. Include these only as transparent scenarios if authorized and cross-check treatment of path stops against deterministic cases. Synchronized block sampling of real qualified joint days is a different tool with its own stationarity and state assumptions. Synthetic verification does not establish direction, costs, or real pass odds. E1 model and synthetic example.

<a id="fml-012"></a>

### FML-012 · Calibration, sizing and account constraints

The book maps a binary probability through z=(p−.5)/√(p(1−p)) and signed size proportional to 2Φ(z)−1, then discusses averaging active bets and discretization. Treat z as a modeling transform rather than evidence of significant prediction. For win +G, loss −L and additional cost c in the same units, expectation is pG−(1−p)L−c. With G=8, L=12, c=2, break-even p=.70. If payoffs already include c, omit it here. Evaluate reliability and Brier/log loss on separately timed predictions and check gain/loss magnitudes, exposure and calibration drift. Avoid double-counting overlapping modeled positions, ensure causal tracking of active bets, apply lot rounding and independent exposure, leverage and account limits. Simpler fixed risk sizing is the comparator. E1 conditional payoff arithmetic. No model-derived risk limits or pass probabilities.

<a id="fml-013"></a>

### FML-013 · Break detection

Brown–Durbin–Evans accumulates standardized recursive one-step residuals and compares the cumulative path to critical boundaries under parameter constancy and the model's null assumptions. The book's endpoint-wise SADF feature takes the maximum right-tail ADF statistic across admissible start dates for each fixed end t with a minimum window length. This backward expansion differs from the original full-sample SADF statistic with a fixed start and varying end. A full endpoint series entails a quadratic number of windows before regression costs. For real-time monitoring use only windows ending by the decision and calibrate the chosen scan. Overlapping windows, repeated monitoring and multiple feeds raise false-alarm risk. Unknown breaks, sparse examples and data pipeline changes can look alike. A simple observed data health check or lagged cost/volatility state may suffice. E1 testing framework. [D68](sources.md#d68) · [Study 005](study-005.md)

<a id="fml-014"></a>

### FML-014 · Entropy and encoding

Plug-in H = −Σpⱼ log₂pⱼ with zero-mass terms omitted. For sequence entropy, estimate block probabilities or use Lempel–Ziv match lengths to assess repeatability. Marginal H of binary signs can be one bit for a deterministic alternating sequence. Use past-only sign, quantile or scale bins, state sample support and separate finite-sample and alphabet effects. Sparse blocks induce bias and the relevant value depends on how increments were sampled. Avoid interpreting lower entropy as signed predictability or exploitable edge. Compare with simple volatility, spread and lagged persistence descriptors. E1 definition. [QM-015](quant.md#qm-015)

<a id="fml-015"></a>

### FML-015 · Quote-versus-trade microstructure

Timestamped bid/ask can describe width, midpoint, quote age and update intensity. The trade tick rule signs nonzero trade-price changes and carries the previous sign through zero changes. Roll's spread proxy is 2√(−Cov(ΔPₜ,ΔPₜ₋₁)) for negative covariance under its stylized price model. With quotes available measure quoted spread directly. Kyle-like slope regresses returns or price changes on signed traded size with units explicitly defined. Amihud measures absolute return per dollar traded on its declared clock. VPIN averages absolute buy/sell volume imbalance over equal executed-volume buckets. These estimands need actual market transactions, quantity and sign observations or defensible classification. Depth and cancellation require order messages. Quote-update volume cannot supply those quantities. E1 model and E2 specific counterevidence on VPIN. [D69](sources.md#d69) · [Study 007](study-007.md)

<a id="fml-016"></a>

### FML-016 · Memory-aware batch processing

Use projected columns, sorted time, bounded scans and sparse event endpoints. For an interval requiring prior features and later label resolution, carry declared state or overlap each batch for warm-up/outcome context and emit each event once by decision ownership. An N×T float64 work array needs 8NT bytes before copies. 100 million rows × 20 columns alone occupy about 16 GB decimal. Worker processes, intermediate joins and caches can multiply peak memory. Profile single-process vectorized NumPy and Polars first, avoid nested thread pools, assign bounded parallel work by independent units and verify deterministic results before scaling. GPU value is conditional on compute intensity and transfer cost. E1 resource arithmetic and practitioner design.

<a id="fml-017"></a>

### FML-017 · Hierarchical risk parity

Start with aligned covariance, derive correlation distances such as √((1−ρ)/2), cluster, reorder and recursively divide weight inversely to estimated cluster risk. The book uses inverse-variance allocation within clusters to approximate cluster variance. Common USD, equity beta, volatility and funding exposures can shift together in stress. Clustering/linkage and estimation window are choices. Shrunk covariance or simple fixed exposure may be more defensible with a few sleeves. Compare against joint execution and worst open-equity paths before claiming benefit. E1 algorithm and source simulation. [Study 003](study-003.md) · [Study 008](study-008.md)
