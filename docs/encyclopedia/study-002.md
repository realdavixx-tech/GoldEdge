# GoldEdge Trading Knowledge — Study 002

## Scope and status

Source: Ernest P. Chan, *Algorithmic Trading: Winning Strategies and Their Rationale*, Wiley, 2013. Study status: in progress. This record is a selective, chapter-level study, not a claim that the whole book has been read cover to cover. Original book and any extracted text remain in the local library and temporary review environment, outside Git.

## Source verification and navigation

The verified title page is PDF page 5 and names *Algorithmic Trading: Winning Strategies and Their Rationale* and Ernest P. Chan. The copyright page is PDF page 6 and states copyright 2013 by Chan, John Wiley & Sons, and ISBN 9781118460146 (cloth). The copyright page gives 2013 and the printer number line 10 through 1, indicating the first printing. It does not print a numbered edition statement; record this as the original 2013 Wiley edition, with no edition number stated in this copy. The PDF metadata title is *Algorithmic Trading* and author is Ernie Chan. Local file fingerprint at intake: SHA-256 `1c8b27ebee9f35f964794013e8629e5343c23506fa890ad65783867e8b3518ba`.

The 225-page PDF includes front matter, all eight chapters, conclusion, bibliography, author/site pages and the index. The complete contents page is PDF page 9. Numbered print pages map to PDF pages by adding 18. For example, printed page 1 is PDF 19; chapter starts and the index start independently match that offset. Extractable text is present on 214 of 225 PDF pages. Six numbered pages (printed 86, 132, 190, 196, 198 and 200) have empty page content, consistent with blank leaves; they do not interrupt chapter text. Title, contents, a futures table/figure, a worked futures equation and risk pages were rendered for visual checks. Prose extraction is usable, with line-wrap and ligature artifacts; equations, image-based figures and dense tables still need visual confirmation. No original text or page images are committed.

## Complete contents and relevance classification

All eight chapters directly cover the requested strategy, implementation, market-mechanism or risk priorities. Each is high priority. No chapter is medium or low priority. Reading is selective within chapters and gives priority to the sections below; that does not mean every page or example has been read.

| Chapter | Printed pages | Priority | Progress and focus |
|---|---:|---|---|
| 1. Backtesting and Automated Execution | 1–38 | High | Deep selected pass: data/venue and continuous-futures pitfalls, statistical-null sensitivity, regime change, causal execution and automation. |
| 2. The Basics of Mean Reversion | 39–62 | High | Deep selected pass: stationarity, ADF, Hurst/variance ratio, half-life, cointegration, linear sizing and failure risk. |
| 3. Implementing Mean Reversion Strategies | 63–86 | High | Not started. Resume at printed p. 63. |
| 4. Mean Reversion of Stocks and ETFs | 87–106 | High | Not started. |
| 5. Mean Reversion of Currencies and Futures | 107–132 | High | Not started. |
| 6. Interday Momentum Strategies | 133–154 | High | Not started. |
| 7. Intraday Momentum Strategies | 155–168 | High | Not started. |
| 8. Risk Management | 169–186 | High | Not started. |

Conclusion, bibliography and index are reference material, not additional strategy chapters. The study will distinguish an author-reported backtest from a mechanism, a peer-reviewed empirical finding and GoldEdge evidence.

## Batch 1 checkpoint — Chapters 1–2

### Backtesting and execution discipline

A historical signal is implementation-sensitive. The author gives examples where auction prints, consolidated highs/lows, stale last trades or venue-specific quotes create unachievable reversal signals. For a cross-venue spread, synchronized observations matter; a futures settlement and an ETF close at different clock times are not a simultaneous basis. FX quotes and costs can vary by venue. These points extend the Study 001 distinction between observed prices and executable liquidity (Chan, ch. 1, printed pp. 2–16).

Continuous futures are useful for charting and fitting, but the splice and adjustment method can create a synthetic return or corrupt a spread level. Return back-adjustment and price back-adjustment preserve different quantities; neither substitutes for contract-level P&L with actual rolls. A calendar-spread signal needs price-consistent adjustments, while realized returns, roll transactions and settlement accounting must remain tied to the contracts actually held.

Chan's Chapter 1 significance example is especially useful as a warning about null choice. For one Treasury-futures momentum illustration, the Gaussian test rejects strongly, a simulated return distribution preserving the first four moments gives only an 88% rejection probability, and randomly permuted entry dates produce no equal-or-better result in 100,000 trials. These tests ask different questions and imply different null distributions. None of those figures is a posterior probability that a strategy is profitable, nor does the permutation result correct for all strategy searches or dependence. GoldEdge's frozen block-based inference, exposure-matched baselines and multiplicity rules remain authoritative (Chan, ch. 1, printed pp. 16–22).

The author also emphasizes data-snooping, survivorship, splits/dividends, short-sale restrictions, stale or mismatched futures settlement, and venue changes as strategy-specific threats. A shared backtest/live signal implementation can reduce one class of look-ahead and transcription errors, but it does not fix bad inputs, model drift, fill assumptions, adverse selection or a false economic premise. His platform and vendor recommendations are historical 2013 context and are not adopted as current operational advice (Chan, ch. 1, printed pp. 24–38).

**Harris connection.** A statistical reversal can be a liquidity concession that later recovers, but it can also reflect informed repricing. A price print alone does not distinguish the two. Venue, quote age, size, order eligibility and aggressor information are material; midpoint reversion does not establish a fill or a net edge. See Study 001, MC-013–015 and EX-011/012.

### Mean-reversion and stationarity diagnostics

For the discrete error-correction regression, Chan writes price change as a function of lagged price, deterministic terms and lagged changes. A negative lagged-level coefficient, λ, is the local mean-reverting direction. In the simplified continuous-time Ornstein–Uhlenbeck model, `dy = (λy + μ)dt + σdW`, with λ < 0 and long-run level `−μ/λ`; the implied half-life is `−ln(2)/λ`. This is a model-based speed estimate, not a promise that a trade closes within that time or can survive the path to it (Chan, ch. 2, printed pp. 41–48).

The ADF test asks whether the unit-root coefficient is zero under its specified deterministic terms and lag structure. Hurst/variance-ratio diagnostics compare diffusion with a random-walk benchmark: H below one half or a variance ratio below one is consistent with anti-persistence; values above one half or one are consistent with persistence. Their estimands and nulls differ. A rejection is not an executable-return test; failure to reject does not prove that no short-horizon conditional reversal exists. Results depend on window, lag, transformations, structural stability and multiple pair/horizon searches (Chan, ch. 2, printed pp. 42–47).

For a stationary series or estimated portfolio, the book's illustrative linear rule is a position in units proportional to the negative rolling z-score, with a lookback tied to estimated half-life. Currency quote conventions, hedge ratio, capital limits and position lag determine the actual P&L. The source's USD/CAD demonstration explicitly uses a full-sample half-life, omits transaction costs and has no maximum portfolio exposure; Chan labels it non-practical. A later EWA/EWC/IGE example reports 12.6% APR and Sharpe 1.4, but remains an author backtest illustration, not independently reproduced net evidence or a current opportunity (Chan, ch. 2, printed pp. 48–50 and 59–62).

Cointegration is a stationary linear combination of nonstationary price series, not high correlation. Engle–Granger/CADF first estimates a hedge relation and tests its residual; reversing dependent and independent assets can change the result. Johansen permits a vector system and multiple relations, but eigenvectors/shorter estimated half-life do not by themselves establish stable executable weights. A plausible cash-flow, substitution, settlement or carry link strengthens the economic rationale; structural change can break it. Harris adds the funding and liquidity constraint: a statistical relation can widen beyond available capital or force a liquidation before convergence (Chan, ch. 2, printed pp. 50–58; Harris, Study 001, §§17.3–17.5).

### GoldEdge boundary and resume point

These chapters add theory and practitioner cautions, not permission to reopen any hypothesis. The previously rejected HYP-002 and HYP-004 results remain closed and unchanged. GoldEdge's observed weak five-minute midpoint reversal and its cost-sensitive negative strategy result are context, not a new experiment or a validation of Chan's examples. No market data, historical backtest, strategy implementation, reserved data or broker workflow was accessed in this batch. Any GoldEdge mapping remains E0 until separately authorized, frozen and tested under the existing protocol.

Next batch: study the implementation mechanics and entry/exit choices in Chapter 3 (printed pp. 63–86), then the equity/ETF applications and their selection/break risks in Chapter 4 (pp. 87–106). Record each chapter's exact status and resume page after that batch.
