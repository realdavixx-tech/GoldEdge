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
| 3. Implementing Mean Reversion Strategies | 63-86 | High | Deep selected pass: spread units versus dollar weights, threshold entries/exits, scaling, adaptive hedge ratios and quote-error risk. |
| 4. Mean Reversion of Stocks and ETFs | 87-106 | High | Deep selected pass: equity-pair breaks, ETF baskets, open-gap and cross-sectional reversal, capacity and fill limits. |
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

Next batch: study currency/futures relative value, carry and momentum mechanisms in Chapter 5 (printed pp. 107-132), followed by interday momentum in Chapter 6 (pp. 133-154).

## Batch 2 checkpoint - Chapters 3-4

### Implementing mean reversion

The hedge vector has a position meaning. A price-level spread, such as y - beta*x, represents a fixed number of units. A log-price combination approximates fixed capital weights as prices move. These are different exposures, not interchangeable preprocessing choices. A ratio can be scale invariant for some currency pairs or short-horizon relationships, but it does not establish a stationary economic spread. The signal series, actual quantities, capital, and return accounting must agree (Chan, ch. 3, printed pp. 64-70).

The basic Bollinger implementation enters only after a causal deviation threshold and exits nearer the rolling center. It bounds entry frequency compared with the continuously scaled linear rule, but the entry and exit bands are free parameters. Scaling in as the deviation grows can reduce average entry cost and spread market impact across fills; it also adds exposure precisely while the adverse move is continuing. Chan's fixed-probability example shows that averaging in is not the in-sample profit-maximizing rule when the continuation probability is constant. He argues its out-of-sample risk-adjusted value could differ when volatility and continuation probabilities change. That is a conditional rationale, not evidence that scaling improves net expectancy in a particular market. A break in the relationship can make repeated additions accumulate a large loss (pp. 70-75).

A Kalman pair model treats the intercept and hedge ratio as latent states that evolve over time, and observed price as a noisy linear function of them. The filter predicts the next state and covariance, observes the new price, then updates using the innovation and a gain determined by process and measurement noise. A mean-reversion signal can be the prior prediction error divided by its predicted standard deviation. This adapts to a changing relation without a hard rolling-window cutoff, but the noise variances control how quickly the model chases new prices. They require a frozen, past-only choice. Using the updated state to explain the same observation would erase the very surprise being traded; causal entry must use the pre-update innovation and then execute after the observation is available. Chan's EWA/EWC illustration reports 26.2% APR and Sharpe 2.4, but is a historical author example with no complete costs or independent replication (pp. 75-83).

A single bad trade or quote can create a false extreme and apparent next-bar reversion. In a spread of two large prices, a small error relative to either leg can be large relative to the spread. A backtest can therefore reward corrupted prices, while a live order against a bad quote may fill only at the true market. Source corrections, event time, quote validity and leg synchronization are part of signal integrity, not optional post-processing (pp. 83-85).

The chapter compares GLD-USO price spread, log spread and ratio even though Chan says the two ETFs are not cointegrated. The author reports the price-spread linear rule at about 10.9% APR/0.59 Sharpe, log spread at 9%/0.5 before extra rebalancing costs, and negative performance for the ratio. A threshold Bollinger version reports 17.8%/0.96. These are in-source demonstrations, not a basis for selecting the best transform or trading the pair: the text explicitly admits omitted costs and in-sample parameter/hedge choices. The changing ranking is itself a model-selection warning (pp. 67-72).

### Equities, ETFs and short-horizon reversal

Time-series reversion asks whether one series returns toward its own level. Cross-sectional reversion instead ranks a basket's recent relative returns and expects temporary winners to lag and losers to recover. Chan's simple form sets each next-period capital weight proportional to the negative deviation of that stock's return from the basket mean, normalized so gross exposure is fixed. It is not a cointegration test and needs a point-in-time universe, lagged signal, neutralization choice, next executable prices, short availability, borrow, turnover and market-risk accounting (pp. 87-89, 102-105).

For the buy-on-gap example, the author proposes long candidates after a sufficiently negative overnight gap, retains stocks above a prior moving average as a momentum filter, buys the most negative qualifying gaps and exits at the close. The proposed mechanism is temporary opening sell pressure in names with no fundamental repricing; adverse news can make the gap permanent. The pre-open signal can only approximate the official open, so the backtest cannot use the open print both to decide and to fill. Historical open-gap examples also have venue and auction effects. This is the Harris distinction between urgent liquidity demand that may fade and informed repricing that should not be faded (pp. 92-96; Study 001, MC-013-015 and EX-011).

Chan reports the long buy-on-gap example at 8.7% APR and 1.5 Sharpe for May 2006-April 2012, but its S&P 500 database is explicitly survivorship biased, costs are omitted, capacity is low, and the signal uses an unobserved-at-order-time open. His short mirror reports 46% APR and 1.27 Sharpe with steeper drawdown and short-sale constraints. The traded personal/fund version differs from the published rule, and the version without the long-term trend filter weakened after 2009. These caveats prevent treating the large gross estimates as current or executable evidence (pp. 93-96).

ETF baskets can be more stable than single-company pairs because constituent fundamentals may change more slowly, but the anchor still needs a causal account. Chan's GLD-GDX example breaks when mining costs rise; adding USO is offered as a triplet explanation over 2006-2012. A 2007-only SPY constituent selection yields 98 stocks and a claimed cointegrating basket; its 2008-2012 linear test reports 4.5% APR/1.3 Sharpe, loses performance over time, uses a five-day lookback chosen with hindsight, and reuses the survivor-biased S&P universe. Cointegration at selection time does not guarantee durable weights or convergence before funding and liquidity constraints bind (pp. 90-92, 97-101).

The cross-sectional examples report 13.7% APR/1.3 Sharpe for 2007-2011, with especially high stress-period returns, and 73% APR/4.7 Sharpe for an open-to-close variant. The author characterizes post-publication performance from 2008 as out of sample for the first rule. The universe's point-in-time membership and full costs are not established in the reviewed pages. The intraday variant doubles turnover and inherits an open-time signal/fill mismatch. Harris explains why displayed top-of-book size and midpoint prices do not establish the size that could be completed; Chan also describes declining displayed sizes, hidden orders and adverse selection in stock pairs (pp. 89-90, 103-105; Study 001, MC-015, EX-011/012).

### GoldEdge boundary and resume point

The book's equity/ETF cases give mechanisms and historical author results, not transferable GoldEdge expectancy. An OTC XAUUSD quote series, EURUSD and broker index CFDs do not form the point-in-time stock universe or synchronized venue basket in these examples. No cross-sectional GoldEdge basket or new experiment is proposed here. Existing HYP-002 and HYP-004 outcomes stay closed; previously observed GoldEdge reversal evidence remains cost-limited and unchanged. No market data or backtest was accessed.

Next batch: examine the currency/futures cases, roll/carry accounting and momentum transition in Chapters 5-6 (printed pp. 107-154). Record the same evidence and failure distinctions before proceeding to intraday momentum and risk.
