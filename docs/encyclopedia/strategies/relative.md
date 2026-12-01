# Risk premia, relative value and fundamental strategies

[Catalog conventions](README.md) govern availability, entry timing, sizing, exits and evidence. Each rule below is one reproducible example of a family. Controls and empirical boundaries are part of the entry.

<a id="st-021"></a>

### ST-021 · Cross-sectional momentum / relative strength ranking

**Idea and practitioner use.** Relative winners may underreact to information or carry common factor risks. Unlike own-price momentum, a loser can rise in absolute terms.

**Observable rule.** Point-in-time universe, rank total returns over last 12 completed months excluding most recent month. Equal-weight top and bottom deciles; rebalance monthly. Long-short, or specify long-only as separate mandate.

**Management.** Exit on rank rebalance, delisting or buy-in; account for overlapping cohorts, borrow and cash. Control sector, beta and size intentionally.

**Market, implementation and failure.** Diversified equities, futures or liquid crypto universes. Daily/monthly adjusted returns, memberships and borrow. Automatable. Sharp rebounds, crowding, microcaps and delisted omissions distort results.

**Evidence and falsification.** S04 supports historical intermediate-horizon US equity momentum. L2 S09 addresses own-return momentum, not a refutation of ranks. E0 for proposed specification. Compare to matched sector/size/beta ranks with full short and turnover costs.

<a id="st-022"></a>

### ST-022 · Time-series momentum / absolute momentum

**Idea and practitioner use.** Trend participation or delayed adjustment may sustain an instrument's own excess-return sign; drift alone can produce a long signal.

**Observable rule.** At month end use sign of trailing 12-month excess return; hold one month, size by fixed risk estimated from past data. Distinguish spot appreciation, excess return and rolled futures P&L.

**Management.** Exit on rebalance. Run fixed unit-size counterpart to isolate risk scaling. Charge financing, rolls and changes in exposure.

**Market, implementation and failure.** Futures across commodities, FX, rates and equity indices; position horizon weeks/months. Automatable. Few trends per asset, correlated reversals and financing can overwhelm benefit.

**Evidence and falsification.** L2 S08 supports diversified historical framework, S09 contests incremental value versus historical mean. Test against same-risk unconditional sign; never attribute diversification return to single-market forecasting.

<a id="st-023"></a>

### ST-023 · Pairs trading / statistical convergence

**Idea and practitioner use.** Relative mispricing of related cash flows may close; similar price paths alone cannot establish an anchor.

**Observable rule.** Fit log A=α+β log B on training only, z-standardize residual on prior observations. Short rich/long cheap at z>2, inverse z<−2. Hedge dollar exposures in ratio β, respecting contract units.

**Management.** Exit around z=0 or a fixed time/structural-break stop. Freeze hedge update schedule. Simulate asynchronous legs, borrow recalls and failed hedge.

**Market, implementation and failure.** Stocks, ETFs, futures curves or linked crypto venues. Two synchronized executable books, adjustments, borrow and carry. Automatable. High correlation does not imply stationary spread; tail losses under structural break.

**Evidence and falsification.** L2 S10–11 distance-pair evidence and cost counterevidence; [D17](../sources.md#d17) theory for cointegration, different estimators. Compare to economically matched placebo pairs; include every searched pair.

**Economic and financing test.** Identify why the basis should converge and who can fund both legs while it widens. A linked settlement can bound the terminal basis under its specified contract terms. A statistical hedge can lose that anchor. Mark both legs and reserve cash for leg mismatch, collateral calls, carry and a forced exit before convergence. Label market observations and any simulated cost or risk outcome separately. [Harris §§17.3–17.5](../study-001.md#liquidity-supply-and-convergence--chapters-1520)

<a id="st-024"></a>

### ST-024 · Value tilt / fundamental relative value

**Idea and practitioner use.** Cheap cash flows may compensate for distress or correct overly pessimistic beliefs. Book value can mismeasure intangible-heavy firms.

**Observable rule.** On a dated filing's publication, compute book-to-market with available accounting and price series. Rank eligible positive-book firms within sector; buy top quintile at next fixed rebalance versus sector benchmark.

**Management.** Exit at next quarterly ranking, delisting or mandatory action. Account for dividends, distressed exits and turnover. Short sleeve optional as a separate strategy.

**Market, implementation and failure.** Listed stocks, months/years. Filing timestamps, revisions, delistings, currency and share-class mappings required. Automatable. Value traps, reporting lag and hard-to-borrow glamour names challenge implementations.

**Evidence and falsification.** [D11](../sources.md#d11) defines a related factor, [D12](../sources.md#d12) distinguishes DCF and multiples. Neither validates this screen. Compare sector/beta/size-matched portfolio and account for unavailable filings. E0.

<a id="st-025"></a>

### ST-025 · Commodity curve carry / backwardation tilt

**Idea and practitioner use.** Scarce inventory can make immediate delivery more valuable; compensation to hold price risk may vary with inventory. Curve slope alone does not lock a return.

**Observable rule.** For matching grades and expiries compute c=ln(Fnear/Ffar)/(Tfar−Tnear) in years on positive prices. Rank commodities by c each month excluding near-delivery window. Hold specified futures with dated roll schedule.

**Management.** Rebalance ranks, roll predeclared date, close before delivery restrictions. P&L follows held contract plus collateral, not back-adjustment jumps.

**Market, implementation and failure.** Energy, metals and agricultural futures; weeks/months. Contract chain, expiries, seasonality and fees. Automatable. Delivery squeezes, negative prices, seasonality and liquidity migrations can break rank.

**Evidence and falsification.** S05 inventory and convenience-yield evidence; rejects simple position-pressure explanation. [D13](../sources.md#d13) curve definitions. Test against season/sector-matched exposure with realizable roll and collateral returns. E0 for portfolio.

<a id="st-026"></a>

### ST-026 · FX carry / forward premium

**Idea and practitioner use.** Holding the higher-yielding currency earns a differential while exposed to devaluation and funding shocks. Covered parity relates forwards to funding; it does not make an unhedged position riskless.

**Observable rule.** Quote domestic currency per unit foreign. If forward F<S, buying foreign forward at F offers positive carry if spot stays unchanged. Rank annualized ln(S/F) at common tenor; long high and short low ranks.

**Management.** Close or roll at specified maturity; net forward points, two-sided pricing and collateral in base currency. Track nonlinear portfolio losses in funding squeezes.

**Market, implementation and failure.** Deliverable FX forwards and NDFs, weeks/months. Need dated spot, curves/forwards, calendars and fixing terms. Automatable. CFD swaps are a separate broker contract. Crowded positions unwind jointly.

**Evidence and falsification.** [D18](../sources.md#d18) parity identity under assumptions; E0 for rankings. Distinguish covered arbitrage from currency exposure. Compare to same USD/funding beta benchmark, stress correlated depreciation.

<a id="st-027"></a>

### ST-027 · Crypto funding basis / cash-and-carry

**Idea and practitioner use.** Perpetual premiums can transfer funding from longs to shorts. A trader offsetting spot delta still bears venue and collateral risk.

**Observable rule.** For a linear perp example, when *currently announced* next funding receipt exceeds frozen financing, borrow, fees and exit buffer, buy q spot and sell q perp on executable quotes. Forecast later rates separately.

**Management.** Close both legs at fixed horizon or convergence; update actual funding, haircut and margin path. Inverse contracts need a different hedge and collateral model.

**Market, implementation and failure.** 24/7 crypto, hours/days. Two tradable books, perp rules and settlement clock. Automatable with reconciliation. Rates can flip; legs may liquidate or venue may freeze withdrawals.

**Evidence and falsification.** [D19](../sources.md#d19) verifies one exchange's inverse contract mechanics only. No uniform effective funding yield. Compare with fully funded cash at matched collateral, include negative funding, liquidation and failed transfer. E0.

<a id="st-028"></a>

### ST-028 · Event surprise / news drift

**Idea and practitioner use.** Information not yet in expectations can change discounted cash flows or policy exposure. The released value alone omits the expectation.

**Observable rule.** General example: sign of first public earnings minus point-in-time median forecast; buy after a predetermined delivery delay on positive surprise, short on negative. Normalize by past forecast-error dispersion if defined.

**Management.** Exit after fixed session/day horizon. Never credit return between pre-release price and first achievable post-release fill. Include halted names and unresolved exits.

**Market, implementation and failure.** Equities/ADRs, FX, rates, commodities and options with asset-specific release variables and sign models. Timestamps, first prints, consensus vintages and quotes. Automatable conditionally. Co-releases, revision leakage and spread jumps.

**Evidence and falsification.** L2 S01–03 establish selected announcement responses on other instruments, not a universal delayed earnings edge. Compare matched event-time exposure and randomized surprise labels within comparable event classes. E0.

<a id="st-029"></a>

### ST-029 · Calendar / turn-of-month exposure

**Idea and practitioner use.** Pension flows, benchmark rebalancing and liquidity demand can be scheduled. Calendar patterns can also arise from searching many clocks.

**Observable rule.** Hold index exposure from last tradable close before final business day to first executable exit after third business day, using known exchange holidays. Fix entry auction submission before cutoff.

**Management.** Exit specified session even if it gaps. Include overnight risk and financing. Compare identical number and weekdays of invested sessions.

**Market, implementation and failure.** Listed indices or equity futures, monthly cadence. Calendar, futures roll and auction quotes. Automatable. Rule variation across markets and decades creates severe multiplicity.

**Evidence and falsification.** Q02 historical calendar-snooping work, L2 S05 distinct fixing evidence. Test against matched non-month-end windows and adjust for all schedules. E0 exact window.

<a id="st-030"></a>

### ST-030 · Intermarket residual / macro relative value

**Idea and practitioner use.** An economic linkage such as producer equity to commodity prices may transmit information or simply load on common USD and growth shocks.

**Observable rule.** Estimate historical training-only hedge β against commodity futures and broad equity factor. After a predeclared contemporaneously known commodity shock, measure producer's *lagged* residual and trade only next fresh quote on a fixed contrast.

**Management.** Exit on fixed horizon; hedge matched beta with synchronized fills. Include futures carry, equity borrow and FX conversion.

**Market, implementation and failure.** Commodity producers, FX proxies, indices, hours to weeks. Synchronized venues, calendars, total returns. Automatable. Non-overlapping hours, changing hedging policies, exchange closures create phantom leads.

**Evidence and falsification.** L2 S04/S18 venue leadership studies are adjacent evidence only. Compare to common-factor-only forecasts with clock shifts and first genuinely tradable follower price. E0.
