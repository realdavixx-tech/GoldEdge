# Study 008 — Antti Ilmanen, *Expected Returns*

## Source verification and reading method

The matching local file is C:\GoldEdge-Library\Books\Expected Returns_ An Investor's Guide to Harvesting Market Rewards - PDFDrive.com by Ilmanen Antti.pdf. The cover and title page identify *Expected Returns: An Investor's Guide to Harvesting Market Rewards*, Antti Ilmanen, Wiley Finance, with a foreword by Clifford Asness. The copyright page says copyright 2011, first published 2011, ISBN 978-1-119-99072-7. No numbered edition is stated. The PDF metadata adds “PDFDrive.com” to the title; that suffix is not part of the title-page title. The 965-page unencrypted file is 10,903,935 bytes; SHA-256 `C0FCBABFEBB259A3FF676AD2A7BC7F43CD9EA3D63A10D98ACBC2C6AA2B968E0A`.

The complete contents were visually checked: three parts, 29 chapters, Appendices A and B, bibliography and index. The index tail appears on PDF page 965. Numbered body page 1 begins at PDF page 30; the sampled body pages follow the same 29-page front-matter offset. Use printed page references below, with the PDF page locator in the progress table where useful. This is a sampled page map, not a page-by-page audit.

`pdfinfo` and `pdftoppm` were available. Local text extraction and OCR tools were unavailable, so automated extraction quality remains unverified. Rendered text and formulas are visually legible on sampled pages; key chapter, equation, figure and table pages were checked at readable scale. The full source and rendered pages remain outside Git. Only independent notes and short mathematical identities are retained here.

The book was published in 2011 and most examples end in 2009 or 2010. Treat the author's empirical tables as dated, source-reported evidence. Selected original primary research records were checked to assess scope and competing explanations; no alternative book preview was searched, and no market prices or GoldEdge directional outcomes were accessed.

## Complete contents and relevance classification

Priority is incremental usefulness to explain return sources and generate future, economically grounded strategy questions after Studies 001–007. “Deep, section-led” means relevant sections were studied closely; it does not mean every page of that chapter was read linearly. “Selective” means targeted sections or examples were read; “deferred” means no substantive study is claimed.

| Ch. | Title | Priority | Status and studied locations |
|---:|---|---|---|
| 1 | Introduction | Medium | Selective: return-source taxonomy and forward-looking indicators, pp. 1, 21. |
| 2 | Whetting the appetite: Historical averages and forward-looking returns | Medium | Selective: historical-sample pitfalls and forward indicators, pp. 41, 51, 61. |
| 3 | The historical record: The past 20 years in a longer perspective | Medium | Selective: cross-asset return-history framing, pp. 71, 81. |
| 4 | Road map to terminology | Medium | Selective: time variation, measurement, currency denomination and risk-adjusted returns, p. 91. |
| 5 | Rational theories on expected return determination | Medium | Selective: time-varying risk premia and limits of constant-premium assumptions, p. 111. |
| 6 | Behavioral finance | High | Deep, section-led: representativeness versus conservatism, investor biases and limits to arbitrage, pp. 131–151; visual check at PDF p. 170 / printed p. 141. |
| 7 | Alternative interpretations for return predictability | High | Deep, section-led: risk compensation versus market inefficiency and data-mining explanations, pp. 151–179; visual check at PDF p. 190 / printed p. 161. |
| 8 | Equity risk premium | Medium | Selective: dividend-discount decomposition and equity-bond premium, pp. 211–241; visual equation check at PDF p. 240 / printed p. 211. |
| 9 | Bond risk premium | Medium | Selective: yield-curve components, mean-reverting rate expectations and term premium, pp. 251–271; visual check at PDF p. 280 / printed p. 251 and notes at p. 271. |
| 10 | Credit risk premium | Medium | Selective: default, recovery, spread compensation and crisis concentration, pp. 301–311; visual check at PDF p. 330 / printed p. 301. |
| 11 | Alternative asset premia | Medium | Selective: liquidity, capacity, transparency and the difficulty of interpreting hedge-fund/alternative histories, pp. 321–351; visual check at PDF pp. 350 and 380 / printed pp. 321 and 351. |
| 12 | Value-oriented equity selection | High | Deep, section-led: valuation ratios, sector neutrality, competing risk and behavioral explanations, long convergence horizons and strategy design, pp. 381–411; visual checks at PDF pp. 410 and 420 / printed pp. 381 and 391. |
| 13 | Currency carry | High | Deep, section-led: carry construction, forward/spot interpretation, volatility and crash risk, time variation and implementation, pp. 421–451; visual checks at PDF pp. 450, 455, 460 and 470 / printed pp. 421, 426, 431 and 441. |
| 14 | Commodity momentum and trend following | High | Deep, section-led: time-series versus cross-sectional momentum, moving-average signal families, market coverage, horizon and reversals, pp. 451–471; visual checks at PDF pp. 480 and 490 / printed pp. 451 and 461. |
| 15 | Volatility selling (on equity indices) | High | Deep, section-led: insurance interpretation, variance/correlation/skewness premia and asymmetric losses, pp. 471–501; visual checks at PDF pp. 500, 510 and 520 / printed pp. 471, 481 and 491. |
| 16 | Growth factor and growth premium | Medium | Selective: investor-growth expectations, dilution and market-cap growth versus investor return, pp. 511–531; visual check at PDF p. 540 / printed p. 511. |
| 17 | Inflation factor and inflation premium | Medium | Selective: inflation-linked bond yields can combine expected inflation, real rates and liquidity, pp. 531–551; visual checks at PDF pp. 560 and 570 / printed pp. 531 and 541. |
| 18 | Liquidity factor and illiquidity premium | High | Deep, section-led: liquidity as both trading cost and priced co-movement, liquidity regimes, funding feedback and forced selling, pp. 551–581; visual checks at PDF pp. 580, 590 and 600 / printed pp. 551, 561 and 571. |
| 19 | Tail risks (volatility, correlation, skewness) | High | Deep, section-led: bad-state dependence, negative skew, volatility feedback, option-implied tail prices and diversification failure, pp. 581–611; visual checks at PDF pp. 610, 620, 630 and 640 / printed pp. 581, 591, 601 and 611. |
| 20 | Endogenous return and risk: Feedback effects on expected returns | High | Deep, section-led: leverage, intermediary funding, crowded positions, forced unwinds and destabilizing feedback, pp. 611–621; visual checks at PDF pp. 645 and 650 / printed pp. 616 and 621. |
| 21 | Forward-looking measures of asset returns | High | Deep, section-led: separate cash income, price change and carry; distinguish observable price-based measures from unknown expected returns; cross-asset comparability limits, pp. 621–641; visual checks at PDF pp. 655 and 665 / printed pp. 626 and 636. |
| 22 | Interpreting carry or non-zero yield spreads | High | Deep, section-led: expected-price-change versus risk-premium interpretations of currency, bond, equity and commodity spreads, pp. 641–661; visual checks at PDF pp. 670 and 680 / printed pp. 641 and 651. |
| 23 | Survey-based subjective expected returns | Medium | Selective: survey views can represent expectations but contain incentives, selection, timing and calibration issues, pp. 661–671; visual checks at PDF pp. 690 and 695 / printed pp. 661 and 666. |
| 24 | Tactical return forecasting models | High | Deep, section-led: linear forecasts, indicator normalization, overlapping predictors, signal combination and benchmark-sensitive results, pp. 671–691; visual checks at PDF pp. 700 and 710 / printed pp. 671 and 681. |
| 25 | Seasonal regularities | Medium | Selective: calendar-month variation and lottery-demand interpretation, pp. 681–701; visual checks at PDF pp. 715 and 720 / printed pp. 686 and 691. |
| 26 | Cyclical variation in asset returns | Medium | Selective: realized returns around business-cycle phases and regime-turning risk, pp. 701–721; visual check at PDF p. 730 / printed p. 701. |
| 27 | Secular trends and the next 20 years | Low | Deferred: long-range macro and asset-allocation forecasts are especially time-specific and add little to the intended strategy-horizon study. |
| 28 | Enhancing returns through managing risks, horizon, skill, and costs | High | Deep, section-led: leverage and risk allocation, trend/carry crisis behavior, return asymmetry, costs, horizon and passive beta versus active alpha, pp. 721–781; visual checks at PDF pp. 770, 780, 790 and 800 / printed pp. 741, 751, 761 and 771. |
| 29 | Takeaways for long-horizon investors | Medium | Selective: passive beta versus active alpha and cost/skill framing, pp. 781–791; visual check at PDF p. 810 / printed p. 781. |
| — | Appendices A–B, bibliography and index | Medium | Selective back-matter check for definitions and provenance. Bibliography was not exhaustively audited; index tail and completeness checked. |

## Principal findings

### Expected return is a source question

Ilmanen organizes returns along three linked views: asset class, dynamic strategy and underlying risk factor. The same realized payoff can be described as a return from owning an asset, following a rule or bearing a factor exposure. Those descriptions are not competing proofs of why it paid. Distinguish at least four mechanisms: compensation for systematic risk; compensation for supplying liquidity, insurance or balance sheet; behavioral or information-related price correction; and contractual cash flow/roll mechanics. Mechanisms can coexist. A historical premium alone cannot decide among them (Chs. 1, 5, 7).

For a holding interval, keep the accounting and the forecast separate:

    gross total return = price return + signed cash-flow return + signed contract-carry return
    net total return = gross total return − execution-cost return
    expected net return = expected gross total return − expected execution-cost return

Each term must use the same declared initial-notional or capital basis. Contract financing is signed: a debit belongs in the carry term once, so it must not also be subtracted as a second generic financing cost.

For a spot-like price P and distributions C, the one-period total return is (P[t+1] + C[t+1] − P[t]) / P[t]. On a CFD, the price path and broker financing are distinct cash flows; the latter is contract- and holding-time-specific. This identity does not tell us whether either term is predictable or adequately compensated.

In a factor representation, a risk-premium interpretation can be written E[R_i] − R_f = β_i′λ, where β_i is exposure to priced risks and λ their required compensation. The equation is a model statement, not an observable decomposition. Risk exposure, omitted factors, changing risk aversion and market mispricing can produce similar historical patterns. Ilmanen repeatedly treats forward-looking expected returns as unobservable estimates, not directly observed signals.

### Why the other side may accept an unfavorable expected price

Participants can rationally trade away expected return to hedge currency, inventory, duration, inflation, crash or liability risk; obtain immediacy; meet mandates or benchmark needs; rebalance; or use scarce balance sheet. Other participants can be systematically biased, slow to incorporate information or constrained from arbitraging a discrepancy. Grossman–Stiglitz's costly-information result gives a theoretical reason small price inefficiencies may persist: if prices fully revealed costly information, informed traders would not recover the cost of acquiring it [D57](sources.md#d57).

Neither story licenses inferring counterparty motive from a chart. A counterparty's identity, forced status, information set and reason for trading are often unobserved. In GoldEdge's intended data, prices and quotes can describe the price path and quoted spread; they generally cannot identify whether a move came from hedging, information, dealer inventory, forced deleveraging or voluntary speculation. Use such causes as competing, falsifiable explanations, not as labels assigned after a profitable-looking move.

### Behavioral underreaction, overreaction and value

The book sets underreaction and overreaction side by side. Conservatism can make investors underweight statistically reliable but unsalient information; representativeness and extrapolation can make a short, vivid trend seem more informative than it is. The effect therefore depends on the information and population; “markets underreact” and “markets overreact” are not mutually exclusive universal laws (Ch. 6, pp. 131–151).

Value signals compare price with a slow-moving anchor such as book equity or earnings. A low price-to-book or high earnings yield can forecast convergence if growth expectations are extrapolated too far and realized growth subsequently disappoints. The competing rational explanation is that apparent cheapness reflects distress, systematic bad-state exposure, liquidity, leverage or unmeasured risk. Ilmanen's value chapter reports long historical relative-return patterns but also emphasizes long, uneven holding periods, sector exposures and liquidity-related losses; the return decomposition itself cannot identify behavioral mispricing. De Bondt–Thaler's monthly-stock reversal results support a specific long-horizon overreaction hypothesis in their 1926–1982 sample, but their 36-month reversal design does not establish intraday or CFD efficacy [D60](sources.md#d60).

For GoldEdge, this is mainly a horizon and data warning. XAUUSD and equity-index CFD quotes lack the point-in-time firm fundamentals required for stock-selection value; a market-level valuation series would be slow, revised and not a 15-minute signal. Long-run valuation mean reversion must not be relabeled short-horizon price mean reversion.

### Momentum and trend

Ilmanen's commodity-trend chapter describes signal families that compare current price or recent return with a past window, including moving averages, time-series direction and cross-sectional ranking. A generic time-series construction is m[t] = sum of past returns over a fixed lookback and direction[t] = sign(m[t]); this defines a signal family, not a preferred lookback or an independently validated GoldEdge rule. The author sees multi-month persistence and reversal at longer horizons, with different behavior across strategies and asset classes (Ch. 14, pp. 451–471).

The proposed mechanism includes gradual information incorporation, slow-moving capital and investor underreaction; a rational account can instead treat trend returns as bearing systematic crisis or liquidity risk. Commercial hedgers may trade to reduce price risk while speculators absorb it, but futures studies do not prove this is the explanation for a broker CFD quote path. Moskowitz, Ooi and Pedersen report time-series momentum in 58 liquid futures/forwards across equity indexes, currencies, bonds and commodities over 1985–2009, with persistence at one-to-twelve-month horizons and partial longer-horizon reversal. This is published empirical evidence at those instruments/horizons, not an intraday result; the limitations and competing inference in the existing LIT-002 S08/S09 records remain relevant.

Compression from monthly to 15-minute signals is not justified by the same mechanism. It changes participant population, holding costs, noise, latency, spreads and the source of the return. The [existing ST-022](strategies/relative.md#st-022) rule family can be cross-referenced, but this study creates no new strategy or preferred setting.

### Carry and yield spreads

Carry is the return available if prices, rates or a futures curve stay as expected, not a guarantee of total return. For an FX position long a higher-yield currency H and short a lower-yield currency L, with s defined as domestic currency per unit of H, a small-return approximation is

    R_carry ≈ (i_H − i_L)Δt + Δs

before transaction costs, financing basis and crash losses. The differential is an observable forward/cash opportunity only when the rates or forwards for the matching horizon are observed. Under uncovered interest parity, expected spot movement would offset carry; the historical forward-premium puzzle is not a free, riskless profit. A retail CFD's overnight swap is not a substitute for matched interbank forward points, and at intraday horizons daily carry is usually not the hypothesized directional mechanism.

Ilmanen treats currency carry as both a return opportunity and an asymmetric risk-bearing position. High-yield investment currencies can suffer negative skew and losses during global volatility shocks. Brunnermeier, Nagel and Pedersen link carry exposures, speculative positions and crash risk in major currencies, offering funding constraints and synchronized unwinds as mechanisms; this is evidence from their sampled currency data, not a signal that GoldEdge can observe from prices alone [D53](sources.md#d53). Menkhoff et al. find global FX volatility risk is important for the cross section of carry returns, with liquidity risk also relevant but smaller in their five carry portfolios [D54](sources.md#d54). The two studies support risk compensation as a serious explanation, not a universal or current net payoff.

For futures, curve shape can make a roll component positive or negative. Spot movement, roll yield and collateral income must be accounted for without double counting. Commodity curves require dated contracts and actual roll rules; spot-like CFDs and their broker financing are different claims. FX carry maps to [ST-026](strategies/relative.md#st-026) and commodity carry to [ST-025](strategies/relative.md#st-025), with the source/data distinctions in the matrix.

### Volatility, correlation, liquidity and tail compensation

Short volatility is economically like selling insurance: option buyers pay for convex protection; the seller earns premium in exchange for gap, jump and volatility-clustering losses. A conceptual variance premium is

    VRP[t,H] = E_t^Q[RV[t,t+H]] − E_t^P[RV[t,t+H]]

where Q is the risk-neutral measure, P is the physical measure and RV is realized variance over horizon H. A positive gap is compensation only after defining the variance payoff, forecasting expected realized variance, hedging, execution and tail risk. Carr and Wu estimate variance risk premia using option-derived variance-swap rates versus realized variance on five indexes and 35 stocks; options data are essential to their construction [D56](sources.md#d56). GoldEdge CFD price bars do not contain this option premium. A directional CFD is not a short variance swap.

The author's equity-index volatility-selling examples end near the 2008 crisis and show why a high historical Sharpe ratio can obscure infrequent, large losses (Ch. 15, pp. 471–501). Index-option skew/correlation trades use option surfaces unavailable in the planned CFD data. A short-volatility story is not validated by calm price bars or a low recent ATR.

Liquidity can mean a transaction cost, a market state or a priced exposure to common liquidity shocks. Acharya–Pedersen's liquidity-adjusted asset-pricing model shows that expected returns can depend on both average liquidity and covariance between an asset's return/liquidity and market return/market liquidity; their empirical tests use NYSE/AMEX stocks, 1963–1999 [D55](sources.md#d55). Illiquidity can earn a long-horizon gross premium because holders accept a price discount for poorer liquidity, but the holder may be unable to sell when funding is scarce. A CFD quote spread is a cost observation; it is not a liquidity-risk premium earned by trading. The bid/ask data also do not identify global depth, available size or realized fills; see [Study 007](study-007.md).

The book's Ch. 18–20 synthesis emphasizes feedback: volatility raises haircuts and funding needs; deleveraging reduces liquidity; falling prices increase risk and margin pressure; correlated liquidation increases market-wide volatility and correlation. A provider with a nominal ability to supply liquidity can become a forced demander. This mechanism explains why a premium may be largest when harvesting it is least survivable. It does not imply that every volatility spike predicts reversal or continuation.

### Forecasts, regimes, and diversification

Value and carry are ex ante opportunity measures; their level can be high because expected cash-flow growth is poor, compensation for risk is high, or a price is wrong. The book emphasizes that forward-looking valuation measures can be weak short-term predictors and can fail after structural change (Chs. 21–22). A yield spread or backwardated curve cannot be read as a pure forecast of future spot change.

Tactical forecasting chapters use normalized predictors and linear combination, but the target, predictor clock, benchmark and scaling matter. The author's reported monthly models use histories and market classes unlike GoldEdge intraday CFD data (Ch. 24, pp. 671–681). Predictor normalization removes units, not look-ahead, collinearity, parameter uncertainty, multiple testing or nonstationarity. The current frozen [research protocol](../RESEARCH.md) remains controlling and unchanged.

Diversification must be based on different economic exposures and synchronized executable paths, not different indicator names or symbols. Equity, USD, volatility, liquidity, funding and trend/carry exposures can overlap; correlations and skew can worsen together under stress. Ilmanen's 1985–2009 style comparisons show trend-following proxies sometimes offset carry during global-equity stress, but chapter notes say the style proxies subtract estimated trading costs rather than fees (Ch. 28, pp. 751, 771). Treat that as source-reported portfolio evidence, not proof that any chosen GoldEdge blend will diversify or pass a drawdown limit.

## Connections to Studies 001–007

- Harris Study 001 explains liquidity demand/supply, immediacy, inventory and informed flow. Ilmanen adds the asset-pricing perspective: liquidity and funding shocks may be compensated over long horizons and can co-move across assets. A broker quote alone cannot tell which participant mechanism operated.
- Chan Study 002 separates signal family, assumptions, costs and failure conditions. This study adds the reason a return might be paid and warns that low-frequency carry/value/momentum cannot simply be scaled down to an intraday horizon.
- Carver Study 003 supplies risk-normalized forecasts, portfolio diversification and drawdown discipline. Ilmanen adds that premia can be skewed, regime dependent and concentrated in illiquid bad states; long-run Sharpe and low average correlation are insufficient.
- Aronson Study 004 and Pardo Study 005 control search and historical selection. Ilmanen's many assets, horizons, predictors, strategies and regime slices make the searched family part of evidence, not an editorial detail.
- Kaufman Study 006 catalogs trend, reversal, breakout and seasonality rules. Ilmanen helps distinguish economic compensation from indicator construction; none of those formulas themselves prove an edge.
- Kissell Study 007 explains executable costs and observability. This study adds the counterparty's possible risk-bearing motive but retains the distinction between historical quotes, actual fills, and a premium net of costs.

## Evidence classification and limitations

Mathematical identities and asset-pricing models are E1 within their assumptions. Ilmanen's history and case studies are E2 source-reported evidence for the stated sample, asset class and method, not independently replicated here. The selected original papers are also E2 for their specific samples; D53–D60 record method and scope. No E3/E4/E5 GoldEdge return claim was made. Every GoldEdge instrument-specific application, intraday transfer, cost estimate, FTMO suitability and strategy selection remains E0/unknown.

The book's evidence window mostly ends in 2009/2010; it is not a current premium estimate. Its long-run observations contain structural, financing, contract, leverage and survivorship choices. Published theoretical stories do not identify a unique cause. Where two explanations fit the same returns, preserve both until an observable differentiator exists.

## Resumable progress checkpoint

The planned Study 008 scope is complete: high-priority chapters 6–7, 12–15, 18–22, 24 and 28 received a deep, section-led review; the 15 medium-priority chapters received the selective passes listed above; Chapter 27 and nonessential back matter were deferred. The next session should start from the [mechanism matrix](study-008-mechanism-matrix.md) and [GoldEdge applicability assessment](study-008-applicability.md), not reread completed source chapters. Source extraction remains automatically unverified. No market data, directional features, backtests, optimization, hypotheses, reserved partitions, strategy protocols, execution-cost assumptions, broker workflows or acquisition workers were changed.
