# Study 009 · Advances in Financial Machine Learning

## Source and navigation

The local title and copyright matter identify Marcos López de Prado, *Advances in Financial Machine Learning*, John Wiley & Sons, Hoboken, copyright 2018. ISBNs 978-1-119-48210-9 (EPUB), 978-1-119-48208-6 (hardcover), and 978-1-119-48211-6 (ePDF). Wiley identifies the matching hardcover as the first edition. The local EPUB is a repackaged copy, with converter metadata in the container. Edition identification rests on the title/copyright matter and publisher comparison. [D61](sources.md#d61)

The 14,190,659-byte file has SHA-256 `3763828c757aebbf741e094f20407ae5798e1ee4193589c4a59cec313e4808f1`. ZIP CRC, manifest membership and strict UTF-8 spine decoding passed. Seven spine items include the cover and six content files. All 244 NCX links resolve, and all 22 chapters across five parts plus author matter, exercises, references and the index are present. This establishes structural completeness against Wiley's contents, with no print collation. The EPUB is reflowable with no page-list or page-break map. Section numbers below are local locators. Print page references come separately from Wiley's hardcover contents and are location aids.

Sampled prose extracts legibly. Many equations and code snippets are JPEGs, so plain text loses math and code. Inspected selected embedded assets for §§2.5, 5.4, 7.4, 10.3, 12.4 and 14.7. Reconcile adjacent prose when an image carries the definition. Original, extracts and image assets remain local.

## Chapter map and coverage checkpoint

Deep means a section-led study of the listed mechanisms. Selective means a targeted pass on the indicated material. Exercises, production code, incidental examples and most bibliographies were outside the reading scope.

| Ch. | Local chapter | Priority and coverage |
|---:|---|---|
| 1 | Financial Machine Learning as a Distinct Subject | Medium, selective §§1.2–1.3. Research workflow and trial discipline. |
| 2 | Financial Data Structures | High, deep §§2.2–2.5. Clock, transaction and activity bars, baskets, causal event sampling. |
| 3 | Labeling | High, deep §§3.2–3.9. Horizon, competing barriers, side and trade selection. |
| 4 | Sample Weights | High, deep §§4.2–4.8. Overlap, uniqueness, sequential resampling and weighting. |
| 5 | Fractionally Differentiated Features | High, deep §§5.2–5.7. Fractional weights, truncation and the stationarity claim. |
| 6 | Ensemble Methods | Medium, selective §§6.2–6.7. Variance reduction, common errors and unreliable out-of-bag independence. |
| 7 | Cross-Validation in Finance | High, deep §§7.2–7.5. Purging and embargo logic. Historical library-specific issues are archival. |
| 8 | Feature Importance | High, deep §§8.2–8.6. Impurity, permutation, standalone value, substitution and pooled panel limits. |
| 9 | Hyper-Parameter Tuning with Cross-Validation | High, deep §§9.2–9.4. Nested selection, objective and search budget. |
| 10 | Bet Sizing | High, deep §§10.2–10.5, selective §10.6. Probability mapping, open bets, discretization. Dynamic limit-price derivation deferred. |
| 11 | The Dangers of Backtesting | High, deep §§11.2–11.6. Trial accounting and selection diagnostics. |
| 12 | Backtesting through Cross-Validation | High, deep §§12.2–12.5. Chronological replay, CPCV construction and dependence. |
| 13 | Backtesting on Synthetic Data | High, deep §§13.2–13.7. Conditional exit analysis using a modeled process. |
| 14 | Backtest Statistics | High, deep §§14.5–14.9, selective §§14.2–14.4. Runs, shortfall, PSR/DSR, classification and attribution. |
| 15 | Understanding Strategy Risk | Medium, selective §§15.2–15.4. Payoff asymmetry and precision uncertainty. |
| 16 | Machine Learning Asset Allocation | Medium, selective §§16.3–16.6. Clustering, recursive allocation and simulation limits. Appendix implementation deferred. |
| 17 | Structural Breaks | High, deep §§17.2–17.4. Recursive residuals versus explosiveness tests. |
| 18 | Entropy Features | Medium, selective §§18.2–18.5, 18.8. Encoding, plug-in and compression estimators. |
| 19 | Microstructural Features | High, deep §§19.2–19.7. Trade classification, price impact, toxicity and required observations. |
| 20 | Multiprocessing and Vectorization | Medium, selective §§20.2–20.6. Array operations, partitioning and memory cost. |
| 21 | Brute Force and Quantum Computers | Low, deferred. Trajectory optimization with discrete state and assumed forecasts has little near-term research value. |
| 22 | High-Performance Computational Intelligence and Forecasting Technologies | Low, deferred. Supercomputer case studies have limited relevance to current data and hardware. |

Resume through the [methodology matrix](study-009-methodology-matrix.md) and [applicability assessment](study-009-applicability.md). The chapter table identifies the exact sections to retrieve. Deferred details are available for later work if a concrete research need arises.

## Synthesis and independent checks

### The observation clock defines the question

Section 2.3 distinguishes fixed clock time, transaction counts, executed quantity and traded notional. Information-driven bars close on signed activity that exceeds an estimate of expected imbalance or run size. A plausible aim is to sample more often when information arrives. Changing the clock also changes weighting, elapsed risk, sample selection and cost exposure. Event frequency can rise simply because spreads, quote traffic or the data feed changed. The §2.5 CUSUM scheme accumulates signed increments and triggers on excursion. It samples states and provides no directional target on its own. Harris and Kissell explain why quote count, signed transactions and fillable liquidity are distinct. [Studies 001](study-001.md) and [007](study-007.md)

The §2.4 basket construction tracks returns from positions specified before the price changes and updates the synthetic series through rolls or rebalancing. A changing weighted sum of price levels can jump even when constituent prices stay flat. Use lagged quantities for the held-interval P&L, and book rolls, multiplier changes, currency conversion and rebalancing costs separately. Enforce synchronized observations for each leg. A synthetic basket level, especially one made with retrospectively adjusted prices, is a feature reference with different semantics from a fillable instrument.

### Labels are timed contracts with the evaluation

Sections 3.2–3.7 move from a fixed-horizon response to a first-hit event with a timeout. Preserve the actual outcome observation interval, distinct from feature availability. A first touch at the midpoint and a simulated bid or ask exit are different observations. Record price gaps, timestamp ties, rejected entries and censoring under a frozen rule. An ambiguous same-bar stop and profit touch needs quote ordering or an explicit ambiguity policy. Dropping adverse or unresolved situations in hindsight changes the population.

The secondary learner in meta-labeling decides whether to take the first model's proposed side. If the primary is fitted, produce training sides by strictly earlier, nested fits to avoid privileged primary predictions. The book’s improvement in precision or F1 is a motivation. Economics depends on loss magnitude, frequency, costs and whether the same improvement follows from a simple spread, volatility or time filter. [FML-003](study-009-methodology-matrix.md#fml-003)

Hypothetical long example. Entry ask is 100.10 and the profit and stop thresholds are +0.30 and −0.20 price units relative to entry. With bid marks 100.35, 99.87, then 100.45 before timeout, the stop is the first observable hit. The loss at the 99.87 quote is 0.23 price units before residual costs and any slippage. A later higher quote cannot change that label. A simulator that books the threshold price of 99.90 needs a defensible execution assumption for the difference.

### Separate four dependency problems

1. **Point-in-time inputs.** Record the latest input timestamp, effective decision timestamp, actual entry and label resolution time. A completed bar is available only after close and any processing lag. Fitting a scaler, encoder, PCA or feature selector using the test block leaks even when every raw feature is causal.
2. **Shared label increments.** Chs. 4 and 7 measure or remove direct reuse of the same outcome increments. §7.4.1 prints an empty intersection in the sentence describing the purge condition. Snippet 7.1 and the three overlap cases confirm the intended condition is a **nonempty** intersection. Use a clearly declared endpoint convention. Chronological fitting additionally requires the outcome to be known at fit cutoff.
3. **Proximity and common shocks.** An embargo removes post-test training rows near a test block. Its length should reflect feature memory and clock/dependence assumptions. A one-percent heuristic or flattening score versus fold count is no proof. Recursive state and contemporaneous multi-instrument features may cross a boundary. Group by common decision time where inputs and shocks are shared. Dependence persists inside retained blocks and enters uncertainty estimates.
4. **Researchers learn from scores.** Repeated outer-fold comparisons consume evidence even when the data pipeline is mechanically correct. Record every choice that could change the selected strategy. Nested selection addresses reuse within one procedure. Changing that procedure using outer scores requires fresh confirmation. Standard K-fold can work in the narrow autoregressive case with uncorrelated errors studied by Bergmeir et al. That result leaves overlapping financial labels and structural shifts unresolved. [D62](sources.md#d62) · [D63](sources.md#d63) · [Study 005](study-005.md)

### Different diagnostics estimate different quantities

CPCV fits all combinations of contiguous test groups, purges/embargoes each split, then assigns one prediction per group to each reconstructed chronological path. It can expose sensitivity to training composition in discovery. Fits can use later regimes when scoring an earlier group. Paths reuse dates, outcomes and training rows. The number of paths is a combinatorial count. It cannot serve as a count of independent market realizations. For equally variable path scores with average pairwise correlation ρ, their mean has variance σ²[1+(m−1)ρ]/m. At m=5 and ρ=.75, this is .8σ². This calculation illustrates why precision or elimination of selection bias cannot be inferred from path count. Split-induced variation and live forecast uncertainty are separate.

CSCV/PBO instead ranks the selected in-sample winner in the complementary sample across symmetric splits of an existing candidate-by-time performance panel. DSR adjusts the Sharpe comparison for estimated selection inflation and return moments. Neither recovers missing trials or substitutes for the frozen chronological paired net endpoint. Date grouping, synchronized block inference, economic hurdles and cost stress remain applicable. [FML-008–010](study-009-methodology-matrix.md#fml-008) · [Study 004](study-004.md) · [Study 005](study-005.md)

### Correct interpretation of features and synthetic experiments

High correlation of a fractionally differenced level with its original price measures retained level information. It does not show that the retained component predicts net returns. ADF rejection on the chosen transformed series is conditional on the tested specification, lag and searched orders. For a truly I(1) process, fractional differencing with order d leaves integration order 1−d under the formal model. Covariance stationarity requires 1−d < .5 under standard ARFIMA assumptions. A fixed finite truncation generally has nonzero weight sum and need not cancel a unit root. The book's E-mini illustration is sample-specific. [D64](sources.md#d64)

Feature importance depends on the fitted model and perturbation. Redundant predictors can substitute for each other. Independent shuffling can also create impossible cross-feature states or destroy serial structure. Group ablation or a conditional perturbation changes the question toward incremental information given related features. Train all grouping, PCA and selection within folds. Gu, Kelly and Xiu report forecasting improvement in their monthly U.S. equities setting. Welch and Goyal document instability of different equity-premium predictors versus a simple historical-mean benchmark. These are separate tasks and neither ranks intraday CFD learners. [D65–D67](sources.md#d65)

Chapter 13 generates model-consistent paths and compares exit rules conditional on the assumed autoregressive process. A simulator can expose a rule’s behavior under stated dynamics and execution assumptions. A smooth Gaussian process omits clustered spread widening, jumps, failures to fill and common adverse shocks unless those are explicitly represented. Selecting the generator and searching exit parameters can simply move overfitting from the realized path into the assumptions. [Study 007](study-007.md) · [FML-011](study-009-methodology-matrix.md#fml-011)

### Monitoring and evidence limits

Ch. 17 separates instability of a regression from explosive behavior of levels. A break alert can justify inspection of the feed, cost state or exposure. It does not by itself select a regime, turn direction or authorize a refit. Ch. 18 entropy depends on encoding and length. Ch. 19 distinguishes trade sign, strategic impact and arrivals of informed versus uninformed trades. The primary VPIN counterstudy finds poor short-run volatility prediction in its E-mini setting and highlights trading-intensity confounding. An analogous CFD measure needs its own defined market observation and benchmark. [D68](sources.md#d68) · [D69](sources.md#d69)

Methods and algebra are E1 under stated assumptions. Book illustrations and external findings retain their named data or simulator scope. Synthetic demonstrations are not market evidence. No GoldEdge directional outcomes were examined and no E3–E5 claim, model choice, strategy registration or account suitability finding was made.
