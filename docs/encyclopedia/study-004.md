# Study 004 — David R. Aronson, *Evidence-Based Technical Analysis*

## Source verification and navigation

Source D36: David R. Aronson, *Evidence-Based Technical Analysis: Applying the Scientific Method and Statistical Inference to Trading Signals*, John Wiley & Sons, copyright 2007. The local title and copyright pages identify the author, publisher, ISBN-13 978-0-470-00874-4 (cloth), and ISBN-10 0-470-00874-1. No numbered edition is stated. The verified PDF is 544 pages, unencrypted, SHA-256 `002784CD6BD1B1E98649BD6A43646E9D6DCC1EFED82AE9CFD08748A514CD1AED`.

The two printed contents pages were visually checked. In the main text, printed page *p* maps to PDF page *p* + 16: printed p. 1/PDF 17, p. 15/PDF 31, and the final index page p. 528/PDF 544 were checked. Front matter uses Roman folios and is not included in that rule. The opening, title, copyright, contents, Chapter 1 start and final index page render; sampled printed pages and figures are legible. The PDF appears image-based. This workstation has `pdfinfo` and `pdftoppm`, but no `pdftotext` or installed Python PDF extraction package; automated text/OCR extraction quality is therefore unverified. Equations and figure labels are being checked against rendered source pages. No extracted text or page images are stored in Git.

## Complete contents and relevance classification

| Chapter | Printed pages | Priority | Progress and selection |
|---|---:|---|---|
| 1. Objective Rules and Their Evaluation | 15–32 | High | Deep pass complete, Batch 1. |
| 2. The Illusory Validity of Subjective Technical Analysis | 33–102 | Medium | Selective pass complete, Batch 1; cognitive and pattern-selection mechanisms only. |
| 3. The Scientific Method and Technical Analysis | 103–164 | High | Deep pass complete, Batch 1; falsifiability, prediction design and objective pattern definition. |
| 4. Statistical Analysis | 165–216 | High | Pending, Batch 2. |
| 5. Hypothesis Tests and Confidence Intervals | 217–254 | High | Pending, Batch 2. |
| 6. Data-Mining Bias: The Fool's Gold of Objective TA | 255–330 | High | Pending, Batch 3. |
| 7. Theories of Nonrandom Price Motion | 331–388 | Medium | Pending selective review, Batch 3; focus on the book's competing explanations and their testability. |
| 8. Case Study of Rule Data Mining for the S&P 500 | 389–440 | High | Pending, Batch 4. |
| 9. Case Study Results and the Future of TA | 441–474 | High | Pending, Batch 4. |

Appendix: the proof that detrending is equivalent to benchmarking against position bias (pp. 475–476) is high-priority targeted material. Notes (p. 477 onward) will be checked selectively for the case study's provenance and methods. The index is a navigation aid, not a studied chapter. The book will not be represented as fully covered.

## Batch 1 checkpoint — Chapters 1–3

### A rule must say what can be traded and when

Aronson's programmability criterion calls a technical method objective only when it can be specified as a program whose output is an unambiguous market position (ch. 1, pp. 15–18). The output can be binary, long/short, or graded; thresholds can be fixed or variable, and a multi-threshold rule can retain its state until an opposing event. This is a useful auditability standard, not evidence of predictive power. Objective code can faithfully encode look-ahead, a poor hypothesis, or a highly selected rule. The input, signal time, position transition, executable entry/exit and sizing still need separate definitions.

Historical performance needs a null that matches the tested rule's market exposure. In the book's always-invested binary example, a no-information rule's expected return is

`ER₀ = p(L) × μ − p(S) × μ`,

where `p(L)` and `p(S)` are the fractions of time long and short and `μ` is the tested market's average daily change. Thus `ER₀ = (p(L) − p(S)) μ` when the two states exhaust time. A 90%-long random rule appears to earn more than a 60%-long random rule in an upward-trending sample even though neither predicts returns. Aronson's worked S&P 500 example uses Jan. 1976–Dec. 2004 and reports annualized expected returns of 7.31% and 1.78% for those two random position biases (pp. 24–28). Those are a mathematical illustration, not strategy evidence. Detrending by subtracting the sample's mean daily log return from each daily change makes the no-skill benchmark zero under the stated setup; the appendix proves equivalence to subtracting a position-matched benchmark (pp. 27–29, 475–476).

GoldEdge already uses an exposure-matched paired benchmark and absolute net-P&L gates. This reinforces why a directional signal must not receive credit for market drift or passive exposure. Aronson's formula assumes a binary fully invested position and a single sample drift; it does not replace GoldEdge's time-varying CFD notional, cash conversion, flat periods, quote-side costs or account-path tests. The book intentionally omits costs in its large rule-search case to isolate predictive information (p. 31). That separation is defensible for a prediction question, but a predictive result is not a profitable trading system: Chan's and Harris's execution/funding mechanisms and GoldEdge's net-cost gates remain necessary.

The book explicitly warns against filling a signal at information that only becomes available at the same close. Its S&P example observes the close and assumes next-session opening execution, then computes position-weighted log returns; lagged or revised information requires its true availability time (pp. 29–31). This aligns with GoldEdge's causal-time protocol. Log return is `ln(P_t/P_{t-1})`; use the price and quote convention actually available, not an assumed same-close fill.

### Subjective patterns and the method of testing them

Chapter 2's selected contribution is a mechanism for researcher error, not a blanket empirical refutation of every discretionary practice. Confirmation bias makes supporting examples easier to notice and contradictions easier to discount; representativeness makes random walks look like purposeful chart structures; perceived patterns can be selected after their outcome is known (chs. 2, pp. 62–71, 93–101). Aronson's critique is strongest when a claim lacks predeclared inclusion/exclusion rules. It is weaker as a universal conclusion about experienced judgment because discretion can encode context not captured by a simple rule; that possibility still requires prospective, falsifiable evaluation and cannot be established by anecdote.

Aronson presents the hypothetico-deductive cycle as observation → hypothesis → prediction → verification → conclusion, while noting that actual scientific work is iterative rather than a rigid recipe (ch. 3, pp. 144–147). A falsifiable hypothesis entails outcomes that would count against it; more precise, riskier predictions expose more ways to be wrong. A rule that can be rationalized after any result is not informative. Falsifiability does not make one favorable sample confirm a theory: the prediction must survive a design that accounts for sampling uncertainty, search and an economically relevant alternative.

The head-and-shoulders example shows how an interpretive pattern can be made testable. Chang and Osler's objective definition uses five detected pivots, relative head/shoulder geometry, volatility-scaled zigzag filters and a bounded time to neckline penetration. Crucially, a pivot is not known at its visual extreme: the zigzag filter confirms it only after an opposing move reaches its threshold, so a valid test must delay the signal until that confirmation (chs. 3, pp. 151–161). Their study used ten filters scaled to recent 100-day volatility, with coefficients from 1.5 to 6.0; those design choices themselves define a search family (pp. 154–155). Aronson reports the cited results as worthless on stocks and only modestly profitable in two of six currencies; the more complex head-and-shoulders rule was outperformed by the simpler zigzag signal and added no value alongside it (p. 160). This is a source-reported E2 summary, not independently reviewed or reproduced here. Its important methodological lesson is that an intuitively recognizable pattern can be late, over-specified and redundant after a simpler feature is controlled.

### Cross-study implications and claim status

- **Harris (Study 001):** a statistically testable price pattern still needs a causal mechanism or a clear predictive claim. Information, inventory pressure and urgent flow can create distinct return/price-response hypotheses; a chart label alone cannot distinguish them.
- **Chan (Study 002):** strategy-specific stationarity, decay, legs, financing and fills remain required. A falsifiable signal does not make a spread stationary or remove execution risk.
- **Carver (Study 003):** forecast normalization, risk sizing and diversification organize a system after a signal is specified; they do not rescue a data-mined or invalid forecast.

**Evidence status.** The expected-return identity and detrending relation are E1 under the stated binary-position/log-return assumptions. The S&P position-bias numbers are Aronson's worked illustration. The head-and-shoulders evidence is Aronson's summary of cited research and remains E2 for that study/population, not GoldEdge evidence. The cognitive discussion is methodological argument, not market-performance evidence. GoldEdge efficacy, broker transfer, FTMO suitability and deployment remain E0/unassessed. No market data, reserved partition, experiment registry result or acquisition artifact was accessed; HYP-002 and HYP-004 remain rejected and closed. No protocol or worker was changed.

**Next checkpoint:** study Chapters 4–5: return distributions, sampling uncertainty, hypothesis tests, p-values, bootstrap/permutation procedures and confidence intervals. Keep the frozen protocol unchanged; record any proposed additions separately after the high-priority study is complete.
