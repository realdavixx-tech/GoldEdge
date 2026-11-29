# Empirical catalog · eligible pre-2022 evidence

LIT-002, reviewed 29 November 2026. Each S identifier is local to this catalog. **Access** describes the parts reviewed, even when a full paper was available. Dates refer to publication or the named preprint version. All intervals below precede 2022. Overlap with 2015–2021 is possible and does not create an independent replication. Common status for every card: E2 for the source's sampled population only; net GoldEdge performance untested, FTMO fit unqualified, deployment unapproved. Where a p-value or fee schedule was unavailable, no numerical value is inferred. “No execution test” means the cited result does not itself establish a strategy's net return.

<a id="s01"></a>

### S01 · Gold and scheduled information

Elder, Miao & Ramchander, *Impact of macroeconomic news on metal futures*, J Banking & Finance, January 2012. Manuscript dated June 2011. **Sample and mechanism:** 2002–2008 gold, silver and copper futures. Growth surprises can change discount rates, USD demand and industrial demand, with different implications for precious and industrial metals. Nineteen scheduled US releases, realized minus Bloomberg survey median, standardized by announcement, time-matched controls and five-minute regressions. **Statistical:** authors report significant responses, with jobs among the influential 08:30 announcements. Gold/silver return explanatory power peaks in the initial five-minute interval for that release group. Volatility and volume can stay elevated longer. **Economic:** neither response magnitude nor persistent volatility pays a trader entering after repricing. No two-sided broker cost test in this result. Group regressions, simultaneous releases and sample-wide surprise scaling restrict causal interpretation. Signs and timing may change across monetary regimes. The rapid decay is the strongest objection to M01. **Access:** manuscript data section, §§5.4–5.5 and publisher abstract inspected. [Article](https://doi.org/10.1016/j.jbankfin.2011.06.007) · [Manuscript](https://mountainscholar.org/bitstream/10217/206884/1/Miao_H_BanFin_2012.pdf)

<a id="s02"></a>

### S02 · Daily macro sensitivity as a competing interpretation

Roache & Rossi, *The Effects of Economic News on Commodity Prices: Is Gold Just Another Commodity?*, IMF WP/09/140, July 2009. **Sample:** nearest gold futures and other commodities/currency, Table 3 headed January 1997–March 2009; some appendix headings extend to May. Use Table 3 for this claim. GARCH surprise regressions allow conditional variance. The payroll coefficient for gold is negative and marked with one star, whereas some industrial exposures differ. **Statistical:** weak individual evidence amid many announcements and commodities; no familywise conclusion extracted. **Economic:** daily response includes the initial jump and common USD exposure. No post-delay return, trading fees or independent implementable alpha established. S01 supplies the timing counterargument. **Access:** table, notes and discussion excerpts. Working paper, not an IMF endorsement. [IMF paper](https://www.imf.org/external/pubs/ft/wp/2009/wp09140.pdf)

<a id="s03"></a>

### S03 · FX information arrival

Andersen, Bollerslev, Diebold & Vega, *Micro Effects of Macro Announcements*, NBER 2002, AER March 2003. Reuters interbank FX quotes, 3 Jan 1992–30 Dec 1998, five-minute returns against USD, release realizations and ex-ante expectations. Conditional-mean jumps depend on surprise, timing and sign; variance can persist longer. **Statistical:** estimated conditional responses, not causal identification of each component of a jointly released report. **Economic:** quoted prices and announcement returns do not supply after-cost profits from a later fill. Legacy currency conventions matter; do not treat the pre-1999 euro series as today's directly traded EURUSD record. No broker slippage estimate. Transfer is the surprise construction and separate mean/variance clocks. Compare S01–02. **Access:** working-paper abstract, data and methodology excerpts. [NBER](https://www.nber.org/papers/w8959) · [Authors' manuscript](https://public.econ.duke.edu/Papers/Other/Bollerslev/Announcement.pdf)

<a id="s04"></a>

### S04 · Where gold information enters prices

Hauptfleisch, Putniņš & Lucey, *Who Sets the Price of Gold? London or New York?*, J Futures Markets, 2016. London spot and COMEX futures, 17-year intraday panel with annual estimates spanning 1997–2014. Joint price-discovery decomposition separates contributions to a common price from relative noise. **Statistical:** estimated New York leadership on average; estimates vary with time and metric. **Economic:** a share of price discovery has no direct mapping to a tradable delay, spread capture or net P&L. Asynchronous quotes, futures rolls, changing hours and electronics affect comparisons. Supports synchronized-feed diagnostics, gives no basis to trade a stale FTMO quote. Contrast the multi-venue finding with single-feed M08. **Access:** publisher metadata, author abstract and annual table in manuscript. [Article](https://doi.org/10.1002/fut.21775) · [Manuscript](https://www.pure.ed.ac.uk/ws/portalfiles/portal/82358957/GoldILS_JFutMkt_Forthcoming.pdf)

<a id="s05"></a>

### S05 · Inventory around institutional clocks

Krohn, Mueller & Whelan, *Foreign Exchange Fixings and Returns Around the Clock*, Bank of Canada staff WP 2021-48, October 2021 version only. Indicative FX quotes Jan 1999–Dec 2019; matching-platform data June 2006–Dec 2019, CME comparisons from Jan 2006. Benchmark customers concentrate orders; dealer inventory can drift before and unwind after fixes. **Statistical:** authors report systematic USD drifts/reversals around fix clocks, with order-flow comparisons. **Economic:** in their Europe-window discussion most windows turn negative at full indicative costs; results change materially when the spread is discounted. Institutional effective spreads are unavailable to GoldEdge by assumption. Benchmark methodology changes, retail fills, DST and unrelated daily seasonality can all alter the result. Most directly relevant to EURUSD. A fix is not synonymous with a gold auction. **Access:** original WP abstract, sample notes and cost section. [Paper](https://www.bankofcanada.ca/wp-content/uploads/2021/10/swp2021-48.pdf)

<a id="s06"></a>

### S06 · Signed FX flow

Evans & Lyons, *Order Flow and Exchange Rate Dynamics*, J Political Economy, 2002. Interdealer DM/USD and JPY/USD, May–Aug 1996. Daily signed order flow enters exchange-rate change regressions alongside public information. Dispersed information and inventory risk motivate aggregation. **Statistical:** explanatory association with contemporaneous moves. Short calendar span and simultaneous flow/price formation limit interpretation as an advance forecast. **Economic:** access to signed trades, timestamps and execution costs determines implementability; no audited net CFD result. Tick counts in Dukascopy are a different observable. S07 distinguishes signed liquidity events from unsigned volume. **Access:** publication manuscript excerpt and Figure 1; detailed executable-cost appendix unverified. [Paper](https://doi.org/10.1086/324391) · [Manuscript](https://static1.squarespace.com/static/5e6033a4ea02d801f37e15bb/t/5f6156d1bcd485523b52e1b2/1600214738028/evans_lyons_jpe.pdf)

<a id="s07"></a>

### S07 · Order-book imbalance

Cont, Kukanov & Stoikov, *The Price Impact of Order Book Events*, 2010 preprint, J Financial Econometrics 2014. Fifty US equities in April 2010, TAQ best-price and size changes associated with orders, trades and cancellations. Estimate short-window price changes against signed order-flow imbalance and depth. **Statistical:** reported relation across stocks and clocks; unsigned traded volume is a weaker explanatory variable. **Economic:** the contemporaneous regression includes the events that move the quote. It does not show predictable post-fill profits. Equity NBBO, hidden liquidity and size filters differ from OTC quotes; no CFD cost model. Use only with observables and a strict availability lag. **Access:** author abstract, sample-description excerpt; no replication. [Preprint](https://arxiv.org/abs/1011.6402) · [Publication](https://doi.org/10.1093/jjfinec/nbt003)

<a id="s08"></a>

### S08 · Slow trend across asset classes

Moskowitz, Ooi & Pedersen, *Time Series Momentum*, JFE, May 2012. Jan 1985–Dec 2009, 58 liquid futures/forwards covering indices, currencies, bonds and commodities. Prior excess returns predict subsequent own returns over intermediate horizons in their tests; a diversified, risk-scaled portfolio is central to the investment illustration. Underreaction is one interpretation. **Statistical:** authors report significant persistence; S09 disputes the strength of inference. **Economic:** institutional excess returns blend carry, sizing and diversification. Contract rolls, financing, margin, hedging and turnover differ on CFDs. Exact cost schedule not verified in the material inspected. No isolated XAUUSD or intraday implication. **Access:** publisher abstract and authors' original-sample metadata; full publisher fetch restricted. No return series downloaded. [Article](https://doi.org/10.1016/j.jfineco.2011.11.003) · [Original sample description](https://www.aqr.com/Insights/Datasets/Time-Series-Momentum-Original-Paper-Data)

<a id="s09"></a>

### S09 · Slow trend under a stronger null

Huang, Li, Wang & Zhou, *Time series momentum: Is it there?*, JFE, March 2020. Futures sample Jan 1985–Dec 2015 in Table 6. Asset-level forecasts, panel tests, bootstrap critical values and a historical-mean comparison. An asset with positive unconditional drift can reward a mostly long position even if the conditioning signal adds little. **Statistical:** weaker single-asset evidence and less convincing pooled significance under the authors' bootstrap. **Economic:** the authors find similar strategy performance from a historical-mean rule. Precise fee assumptions unverified; this is a benchmark objection before assessing CFD costs. Does not invalidate every trend strategy. S08's different sample and portfolio construction matter. **Access:** publisher abstract and Table 6 excerpt. [Article](https://doi.org/10.1016/j.jfineco.2019.08.004) · [Table source](https://down.aefweb.net/WorkingPapers/w717.pdf)

<a id="s10"></a>

### S10 · Relative-value convergence

Gatev, Goetzmann & Rouwenhorst, *Pairs Trading: Performance of a Relative-Value Arbitrage Rule*, RFS, 2006. Daily US stocks, 1962–2002. Form pairs on historical distance between normalized prices; trade divergences in a subsequent period. Substitution or common risks can anchor prices, but numerical proximity alone supplies no contractual anchor. **Statistical:** the paper compares actual pairs to random-pair alternatives; no local significance result. **Economic:** authors report returns exceeding conservative estimated costs in typical cases. Historical execution, bid/ask bounce, borrow and a broad candidate universe affect estimates. S11 is a more demanding cost comparison. US100 and US500 have different constituents and sector risks. **Access:** publisher abstract; exact fee breakdown and portfolio vintages not reviewed. [Article](https://doi.org/10.1093/rfs/hhj020)

<a id="s11"></a>

### S11 · Convergence after realistic frictions

Do & Faff, *Are Pairs Trading Profits Robust to Trading Costs?*, J Financial Research, June 2012. US equities, 1963–2009. Industry matching, commissions, market impact and short fees. **Statistical:** risk-adjusted average result reported for well-matched portfolios; no confidence bounds verified here. **Economic:** a substantially smaller premium remains in selected groups, with broad deterioration after 2002 in their sample. More extensive costs and sample extension qualify S10. Two OTC legs add legging risk, basis and broker adjustments, regardless of index correlation. **Access:** publisher abstract. [Article](https://doi.org/10.1111/j.1475-6803.2012.01317.x)

<a id="s12"></a>

### S12 · Range-break rules and the size of the search

Brock, Lakonishok & LeBaron, *Simple Technical Trading Rules and the Stochastic Properties of Stock Returns*, J Finance, Dec 1992. Daily DJIA 1897–1986. Moving-average and trading-range rules benchmarked against simulated price processes. **Statistical:** buy/sell conditional differences inconsistent with the tested nulls. **Economic:** conditional index returns do not establish tradable modern CFD profits. Selection of familiar rules, regime changes and trading friction matter; no verified executable fee schedule in the reviewed abstract. Compare GE-LIT-007 and S13. A breakout can signal repricing or simply trigger expensive market orders. **Access:** university record and abstract. [Article](https://doi.org/10.1111/j.1540-6261.1992.tb04681.x)

<a id="s13"></a>

### S13 · Rule-mining counterexample in futures

Park & Irwin, *A reality check on technical trading rule profits in the U.S. futures markets*, J Futures Markets, July 2010. Seventeen US futures markets, 1985–2004. Evaluate the best technical rule within its search universe using Reality Check and Superior Predictive Ability inference. **Statistical:** only two markets retained significant economic profits after the authors' snooping adjustments. **Economic:** neither general impossibility nor an estimate for gold CFDs follows. Exact fee/slippage schedule unresolved at abstract access; do not import magnitude. Compare S12's narrower rules and different asset/sample. **Access:** publisher citation and indexed abstract. [Article](https://doi.org/10.1002/fut.20435)

<a id="s14"></a>

### S14 · Volatility across horizons

Corsi, *A Simple Approximate Long-Memory Model of Realized Volatility*, J Financial Econometrics, 2009. Table 1 samples: USD/CHF Dec 1989–Dec 2003, S&P 500 futures Jan 1990–July 2007, Treasury bond futures Jan 1990–Oct 2003. Regression averages daily, weekly and monthly realized volatility, consistent with participants acting across different horizons. **Statistical:** coefficient tests with autocorrelation adjustment and forecast comparisons; persistence can be approximated without literal long memory. **Economic:** variance forecasts have no P&L or transaction costs until tied to an explicit exposure decision. News, structural breaks, seasonal means and stale pricing compete as explanations. Compare GE-LIT-004. Direct use is a lagged risk benchmark. **Access:** paper excerpts, empirical sample notes and estimation table. [Paper](https://doi.org/10.1093/jjfinec/nbp001)

<a id="s15"></a>

### S15 · Portfolio estimation risk

DeMiguel, Garlappi & Uppal, *Optimal Versus Naive Diversification*, RFS May 2009 (online 2007). Seven monthly equity/index/factor portfolio panels; Table 2 includes US sectors 1981–2002, industry portfolios 1963–2004, and country indices 1970–2001. Fourteen allocation models compared with equal weights out of sample. **Statistical:** no consistent dominance across datasets and metrics, rather than proof that all weights are equivalent. **Economic:** turnover, certainty equivalents and a proportional 50 bp per-transaction case matter. No basis for applying that cost to FTMO. Small, correlated strategy sleeves and unstable expected returns expose similar estimation risk. Equal capital can still conceal unequal risk. **Access:** publisher abstract, paper Table 2 and transaction-cost section. [Article](https://doi.org/10.1093/rfs/hhm075)

<a id="s16"></a>

### S16 · Volatility as a sizing input

Moreira & Muir, *Volatility-Managed Portfolios*, Journal of Finance, 2017. US equity market factor 1926–2015. Other factor histories vary; the statement here concerns the market example. A monthly weight inversely related to last month's realized variance reduces exposure in volatile periods. A slowly changing expected return relative to risk supplies a portfolio-choice rationale. **Statistical:** authors report positive spanning-regression alpha for the managed market. **Economic:** the market exercise in Table IV reports sensitivity to trading costs and leverage constraints. Other factors lack comparable implementation-cost estimates. Full-sample normalization is harmless to a scale-invariant standalone Sharpe under their assumptions but unsuitable for sizing against an absolute cash loss floor. S17 tests the real-time allocation interpretation. Market beta scaled monthly gives no evidence for intraday gold direction. **Access:** author-hosted published paper, data description, weight equation and Table IV. [Article](https://doi.org/10.1111/jofi.12513) · [Author copy](https://amoreira2.github.io/alan-moreira.github.io/VolPortfolios_published.pdf)

<a id="s17"></a>

### S17 · Real-time challenge to volatility timing

Cederburg, O'Doherty, Wang & Yan, *On the performance of volatility-managed portfolios*, JFE, October 2020. US stocks, 103 equity strategies including 9 factors and 94 anomaly portfolios. July 1926–Dec 2016 underlying CRSP window, factor histories start at different dates. Direct Sharpe comparisons, spanning regressions and real-time combinations. **Statistical:** Table 1's market Sharpe difference has reported p=0.30; evidence varies by factor. Positive in-sample intercepts coexist with unstable coefficients for implementing the combined portfolios. **Economic:** their out-of-sample combinations generally lose certainty-equivalent return and Sharpe against simple allocations. No broker-specific fee or financing schedule verified. This challenges exploiting the spanning regression while leaving open volatility's use as a risk forecast. Leverage, estimation error and adjustment costs can matter even with the correct volatility direction. GoldEdge should compare against a fixed risk budget and measure breach frequency and return separately. **Access:** original paper, Table 1, Appendix A, conclusions and publisher abstract. [Article](https://doi.org/10.1016/j.jfineco.2020.04.015) · [Author copy](https://www.lehigh.edu/~xuy219/research/COWY.pdf)

<a id="s18"></a>

### S18 · Where US equity indices incorporate news

Hasbrouck, *Intraday Price Formation in U.S. Equity Index Markets*, Journal of Finance, online November 2003. CME transactions and US ETF quotes, 1 March–31 May 2000. A vector error-correction model decomposes how electronically traded futures, floor futures and ETFs contribute to the common index price. **Statistical:** estimated information shares favor the E-mini for both the S&P 500 and Nasdaq-100 in this sample. The MidCap 400 shows a different venue pattern. No significance threshold for a trading signal was estimated. **Economic:** lower frictions and access can attract informed orders. The basis deviation includes carry and is gross of trading costs. A historical information share supplies no payable residual at a broker. Short sample, legacy floor markets and a centered outlier filter in the data preparation are material limitations for causal replay. Combine with S04 before claiming one venue always leads. A CFD, index calculation and futures quote require three explicit symbol identities and timestamp conventions. **Access:** publisher abstract and published data/method sections. [Article](https://doi.org/10.1046/j.1540-6261.2003.00609.x) · [Published study](https://repec.udesa.edu.ar/pub/Finanzas/Journals/Journal%20of%20Finance/58/6/3648197.pdf)

**Existing entries retained.** For five-minute metals seasonality see GE-LIT-001 (Batten et al., 2017; May 2000–Apr 2015), and for the SPY exchange-close effect see GE-LIT-003 (Gao et al., 2018; 1993–2013). Use [LIT-001](../../LIT_001.md) for their original references. Neither establishes a comparable XAUUSD exchange close. For the Shanghai technical-rule record see the version caveat in [the search record](roadmap.md).
