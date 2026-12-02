# Study 010 · Strategy retrieval cards

[Matrix and evidence ledger](study-010-strategy-matrix.md) · [Study and source verification](study-010.md) · [CFD applicability](study-010-applicability.md) · [Astra handoff](study-010-astra-handoff.md)

## Common futures implementation

This notation restates the book's construction. The matrix supplies the evidence, horizon and transfer classification for each card. All examples below use invented numbers. A forecast is a continuous target exposure. Enter, resize, exit or reverse as the target and execution rule require. None of the daily forecast rules specifies a fixed intraday entry, time stop or stop-loss. All fast overlays use information available before order submission. Exact author code parity is unavailable.

- **Prices and P&L.** `P` is the daily additive back-adjusted series, anchored on the current contract with prior history shifted by known roll gaps. `F` is the price of the contract actually held. A return for risk sizing is `r_t = (P_t − P_(t−1))/F_(t−1)`. The adjustment removes artificial price jumps across rolls. Mark and trade raw named contracts. Period gross P&L is prior position × contract multiplier × intervening held-contract price change × current account-currency conversion. Account for both roll legs and their costs separately. Tactic 1 and Appendix B specify maintaining tradable expiries, preferably avoiding delivery, and using roll time/liquidity rather than applying a universal month.
- **Risk.** `E_n(x)` is an EWMA with span `n` and smoothing factor `2/(n+1)`. Estimate daily percent volatility as the square root of the span-32 exponentially weighted variance around the exponentially weighted mean. Annualize with 16 and blend 70% of that estimate with 30% of its ten-year rolling mean. `v` denotes blended annual percent volatility and `s = F*v/16` the daily price-point estimate. For near-zero or negative prices use a price-point estimator directly as in Appendix B. With an arbitrary positive reference, `16*s` remains the volatility exposure denominator. Practical warm-up, data gaps and estimator degrees-of-freedom need explicit conventions. None may use future values.
- **Sizing.** `A_i = C*w_i*IDM*tau/(m_i*FX_i*F_i*v_i)` is the average position, with capital `C`, instrument risk weight `w_i`, portfolio diversification multiplier `IDM`, annual volatility target `tau`, multiplier `m_i`, and base-currency value of one quote-currency unit `FX_i`. A regular capped forecast `f_i` yields target `N_i = A_i*f_i/10`. Use the book's `tau=20%` as its usual illustrative daily target, 10% for relative value and a lower hurdle for less diversified books. None is a GoldEdge risk recommendation. One instrument uses `w=IDM=1`. Position sizing capitals below are examples in the book's futures context.
- **Combining.** Standard scale is target mean absolute forecast 10. Cap each scaled component to [−20,20], average with eligible rule weights, multiply by forecast diversification multiplier `FDM`, then cap combined forecast to [−20,20]. FDM and IDM compensate for different forecast or instrument correlations. The theoretical multiplier is `1/sqrt(w^T rho w)`, with the relevant unit-risk correlation matrix. Use the book's lookup factors where given. A new portfolio needs its own feasible diversification estimate. Forecast signs and continuous positions can leave residual beta even when the underlying scores center around zero.
- **Cost and turnover.** One-way modeled USD cost per contract is commission plus half the quoted spread times point value, converted to account currency. Divide local-currency cost by `m*F*v` to express it in annual-volatility or Sharpe units. Roll debits have two physical sides. Strategy 3 uses a 0.10 SR instrument cost allowance. Strategy 9 uses 0.15 for screening individual rules. If `c` is one-way cost and `k` the number of rolls, the economic limit with two paid sides is `TO_max = (0.15 − 2*k*c)/c`. See [the conflicting printed shortcuts](#edition-discrepancies). Use rule turnover in selection, realized position turnover in evaluation. Historical cost deflation in Appendix B scales the current cost estimate by historical versus current risk. The book’s cost calibration does not follow a CFD fee schedule.
- **Daily order rule.** From Strategy 8 onward, buffer half-width `0.1*A_i`. Round the two boundaries. Keep current holdings inside the interval. Below it buy to the lower bound. Above it sell to the upper bound. Earlier chapters describe sizing without this buffer. Standard historical execution is next daily close, with spread and commission, and excess returns exclude return on cash. A market buy pays ask and a sell receives bid. Broker costs, gap handling and permitted clocks need separate treatment.
- **Trend kernel.** `u_n(t) = (E_n(P)_t − E_(4n)(P)_t)/s_t`. For `n=2,4,8,16,32,64` Table 29 scalars are `12.1,8.53,5.95,4.10,2.79,1.91`. Let `T_n(t)` denote the scaled, uncapped value and `cap(T_n)` its bounded version.

<a id="ge-s010-01"></a>
### 01 · Buy and hold, single contract

**Original.** Hold +1 throughout, roll before delivery or expiration per contract calendar, close when ending the mandate. Initial capital approximates full notional `m*FX*F`. Requires successive tradeable contracts and raw roll prices. Changes in index earnings, rates, risk transfer and futures basis contribute to the return. Costs chiefly come from rolling. Continuous equity exposure can earn a risk premium, while long volatility and some commodity curves have adverse carry. This is the funding- and roll-aware passive counterfactual for later rules. Chapter result Tables 3–4.

<a id="ge-s010-02"></a>
### 02 · Buy and hold with risk scaling

**Original.** With fixed annual volatility estimate `v_fixed`, target `round(C*tau/(m*FX*F*v_fixed))` daily, continuously long if feasible. Close or resize on updated price, FX or investment allocation and keep rolling. No forecast component. Example `C=$100k, tau=20%, v_fixed=16%` for S&P micro. There is no single universal volatility constant. Historical calibration with a fixed estimate must distinguish retrospective risk scaling and what was observable at the decision point. A one-contract minimum is `m*FX*F*v_fixed/tau`. Treat high or underestimated volatility and small positions as sizing failure modes. Tables 5–7, 9.

<a id="ge-s010-03"></a>
### 03 · Buy and hold with variable risk scaling

**Original.** Replace the constant estimate in 02 with the common span-32 and ten-year blended risk estimate. Target rounded +`A` daily. Use available price/risk history, exchange volume/liquidity and contract-level specifications for eligibility. The author screens on annual risk-adjusted cost and minimum capital, and discusses 10% risk for a standalone instrument. Scale more slowly through volatility spikes thanks to the long-run component. Faster changes cut exposure in turbulent periods but can miss rebounds. The return still comes from holding long. Table 9 S&P comparison and Tables 10–11 class medians.

<a id="ge-s010-04"></a>
### 04 · Buy and hold portfolio with variable risk position sizing

**Original.** Apply 03 to multiple long futures. Set each target to `round(A_i)`. Handcrafted weights split risk across dissimilar branches such as asset classes, then among more similar markets. Correct the portfolio risk reduction using IDM, estimated from sub-strategy return correlations or Table 16 for a reasonably diversified set (1/2/3/4/5/6/7 instruments map to 1.00/1.20/1.48/1.56/1.70/1.90/2.10, then 8–14: 2.20, 15–24: 2.30, 25–29: 2.40, 30+: 2.50). The author illustrates stock/bond risk parity, an All Weather allocation, and a generalized risk-premia allocation. Market selection starts from cheap risk-adjusted exposure and admits instruments where the trial portfolio satisfies minimum capital, cost, liquidity and improvement in modeled net risk-adjusted return. At average size the four-contract capital check is `4*m*FX*F*v/(IDM*w*tau)`. Diversification allows more usable exposures. An anticipated correlation offset can disappear in inflation, funding or equity stress. Table 17 is the broad 102-name result rather than the result of holding one market.

<a id="ge-s010-05"></a>
### 05 · Slow trend following, long only

**Original.** Daily `g=E_64(P)−E_256(P)`. Long target `round(A)` if `g>0`, flat otherwise. The chapter introduces the SMA pair before selecting EWMA. Clip to flat during negative trends to reduce exposure to assets in sustained decline, retaining the positive-premium direction. It compares holding a fixed entry size with recalculating it each day; the matrix uses dynamic results. Requires slow-MA history and the common risk estimate. Regime changes, clustered false flips and gap risk matter. Tables 18–20.

<a id="ge-s010-06"></a>
### 06 · Slow trend following, long and short

**Original.** Use `round(A*sign(g))` with the same 64/256 daily pair. A negative trend now opens a short or reverses a long. Rebalance dynamic size and roll until the signal changes. Slow information diffusion, hedging and institutional adjustment could sustain negative as well as positive trends. Equities can rebound violently or have long drift against the short. Higher absolute exposure tests a different risk profile. Tables 21–24.

<a id="ge-s010-07"></a>
### 07 · Slow trend following with trend strength

**Original.** Replace binary direction in 06 with scaled strength. Forecast `cap(1.9*[E_64(P)−E_256(P)]/s)`, target `round(A*f/10)`. Table 29 later gives 1.91. Transition through small positions as the difference narrows. This adds a trade-size assumption about trend strength. A strong forecast near a reversal can increase losses. Tables 25–26 compare continuous and binary exposure. One individually printed equation has an inconsistent slow span. See [edition discrepancies](#edition-discrepancies).

<a id="ge-s010-08"></a>
### 08 · Fast trend following, long and short with trend strength

**Original.** Use `f=cap(4.10*[E_16(P)−E_64(P)]/s)` daily, with the 10% average-position buffer above. Exit/reverse via the moving target and buffer. Same continuation premium, faster recognition of multi-week moves and less stale directional exposure, with greater turnover in chop. At a theoretical zero signal an existing small position can remain in the buffer. This is the daily EWMAC16 rule used by several later chapters. Tables 27–28.

<a id="ge-s010-09"></a>
### 09 · Multiple trend following rules

**Original.** Trade up to six daily EWMAC speeds using the common kernel. Choose feasible speeds for each instrument using annual forecast turnover from T35 `98.5,50.2,25.4,13.2,7.6,5.2` and the 0.15 cost screen. Allocate equally over remaining speeds. For successively excluding the fastest, FDM from T36 is `1.26,1.19,1.13,1.08,1.03,1.00`. Scale and cap, combine and cap, then target and buffer. Liquidity and sufficient capital for the slowest eligible sleeve remain required. Several time scales reduce reliance on one lag but retain common trend exposure. Tables 29–39.

<a id="ge-s010-10"></a>
### 10 · Basic carry

**Original.** For current contract use the nearest earlier expiry where available, or the next later contract if holding the front. `k = (raw near − raw far)/(|delivery-month difference|/12)` in points per year. Use risk-normalized `k/(16*s)`. Smooth separately over 5, 20, 60 and 120 days. T40 forecast turnover is 5.75, 3.12, 1.82 and 1.22. Multiply by 30 and cap. Among affordable spans use equal weights, FDM 1.04/1.03/1.02/1.00 with four, three, two or one remaining (T45). Then common target and buffer. Positive carry means long and negative means short. Expected convergence with a stable spot curve can reflect financing, inventory scarcity, dividends, hedge pressure or insurance; curve changes and slow crowding can offset accrual in one move. Need actual raw maturity prices with aligned clocks and seasonality awareness. Tables 40–48. No reason to equate CFD financing debits with the raw slope.

<a id="ge-s010-11"></a>
### 11 · Combined carry and trend

**Original.** Combine 09 and 10 across affordable variants at instrument level. Give trend 60% and carry 40% in the standard book implementation. Within each family divide its budget over retained variants, take T51 weights and use T52 FDM by number of rules. End with the common capped combined forecast and single buffered target, netting opposing forecasts before execution. Diversification benefits can arise from divergent trend and convergent carry. The combination adds no third prediction. Correlation can change and short-horizon carry is generally small relative to costs. T49–56.

<a id="ge-s010-12"></a>
### 12 · Adjusted trend

**Original.** For uncapped scaled EWMAC2 forecast `x`, use the signed replacement `sign(x)*max(0,min(2*abs(x),40−2*abs(x)))`. This peaks at abs(x)=10 and goes to zero at 20. For speeds 4 and 64 replace capping with `1.25*clip(x,−15,15)`, bounded by 18.75. Other speeds and standard sizing/execution are unchanged. Continuous endpoints fill literal open-interval gaps in the equation. Designed after observing overstrong trend forecasts and possible exhaustion, especially at extremes. Conditional mean and turnover can shift, so the predictive mechanism is uncertain. T57–59 test individual and combined mappings.

<a id="ge-s010-13"></a>
### 13 · Trend following and carry in different risk regimes

**Original.** Compute `V_t = v_t/mean(v_(t−2560),…,v_t)` as printed, roughly ten business years. Obtain `Q_t` as the expanding within-market percentile rank of `V_t` through t. `M_t = E_10(2−1.5*Q)_t`. Multiply uncapped raw trend `u_n` or smoothed risk-normalized carry by M. Keep trend scalars. Use carry scalar 23 for adjusted carry in place of 30. Cap, combine and buffer as usual. Choice of trend-only, carry-only or both changes the configuration. The quartiles 25/75 are for descriptive regime bins. The forecast multiplier is continuous. Financiers withdrawing balance sheet or a two-sided high-volatility market can reduce continuation payoff. Exposure can also be the only driver of improvement. Ten-year denominator and expanding rank require long daily history or an explicitly adapted warm-up. T60 favors trend-only adjustment on historical evidence.

```text
v = blended_daily_risk_available_at_close()
relative = v / rolling_mean_of_own_v
percentile = expanding_rank(relative)
mult = EWMA(2 - 1.5 * percentile, span=10)
f = clip(ordinary_scalar * mult * raw_trend, -20, 20)
adjusted_target = combine_then_risk_size_and_buffer(f, other_rules)
```

**Example.** A stable percentile of 0.8 implies multiplier 0.8. An uncapped +12 trend forecast becomes +9.6 with other inputs fixed. At percentile 0.2 it becomes +20.4, capped at +20. **CFD adaptation.** A shorter past-only percentile or time-of-day conditioned state would be new. Compare unadjusted signal at matched effective exposure. Demand evidence of improved path or conditional prediction separately. A rising-risk regime can also widen spread or create informative jumps.

<a id="ge-s010-14"></a>
### 14 · Spot trend

**Original.** Recover `S_t = S_(t−1) + (P_t−P_(t−1)) − k*year_fraction` using the Strategy 10 annual points carry before normalization, starting from `S_0=P_0`. Apply the multi-speed trend construction on S and trade futures through the common target. Book cites approximately 1/256 per indexed business day. Quote and return observation times must be consistent. The aim is to isolate spot movement from predicted carry; curve error, relative carry and secular rates matter. The futures P&L still includes the economics of holding those contracts. T61–65 show standalone and combined performance weaker than regular trend. An actual spot-style CFD midpoint gives a different input and payoff.

<a id="ge-s010-15"></a>
### 15 · Accurate carry

**Original.** Use basic front-versus-far slope only where the held front contract has no earlier expiry. For non-front holdings the near-vs-held version is retained in the ordinary case. For seasonal markets, take unsmoothed volatility-normalized carry `c_t`, subtract a roughly one-year moving average to obtain seasonal residuals, average by calendar day across past years (ignore Feb 29, ≥3 years recommended), then subtract the day’s historical seasonal pattern from `c_t`. The refined version adds the expected pattern shifted by the roll interval, around 91 days for quarterly rolls. Fixed-month/seasonal holdings require a comparable past cycle and a curve treatment specific to the contract schedule. Feed the corrected curve values to the usual carry smoother, scale, cap and buffer. Relevant actors include crops, storage, dividend timing and roll constraints. T66 shows the more accurate economic measurement did worse as a trading signal. Early history and unobserved roll alignment conventions need to be specified separately.

<a id="ge-s010-16"></a>
### 16 · Trend and carry allocation

**Original.** Let `d_t=R_trend,t−R_carry,t` be the daily relative performance of separate strategy sleeves, with spot trend used in the chapter’s relative-performance derivation. Form `rp_t=sum(d_t … d_(t−255))/tau`, then `W_t=E_30(clip(0.5+rp_t/2,0,1))`. Trend gets W and carry 1−W in the combined forecast. Rebalance once daily by the common rule. A separate static class variant gives equities 10% trend/90% carry and retains 60/40 elsewhere. Both depend on persistence of relative advantage, brittle near regime changes. T67 and T70 report the comparisons. Keep sleeve return inputs time-stamped and net assumptions comparable before shifting capital. No independent return signal.

<a id="ge-s010-17"></a>
### 17 · Normalised trend

**Original.** At the first valid daily `s` start `Z=0`. Add `100*(P_t−P_(t−1))/s_t` each subsequent day. Build `E_n(Z)−E_(4n)(Z)`, divide by daily risk in **Z differences**, then apply T29 scalars, T73 turnover 109.9/56.2/28.7/15.2/9.0/6.5 for the speed screen, and T36 combination. Positions still use the real instrument's risk. Using a standard price filter on Z prevents unusually volatile periods from dominating the signal's history as much as they dominate level-based prices. Delayed risk recognition can leave exceptional moves with outsized weights. T74 reports very small Sharpe improvement with higher turnover and worse average drawdown.

```text
z += 100 * adjusted_price_change / price_point_vol
u = (ewma(z, n) - ewma(z, 4*n)) / vol_of_z_changes
f = cap(t29_scalar[n] * u)
target = real_contract_risk_size(f)
```

**Example.** Price increments +2 at s=1 and +6 at s=4 contribute +200 and +150 to Z. A raw-price filter sees +6 as three times +2. **CFD adaptation.** Apply to causally sampled midpoints with comparable clock and volatility estimate, exclude non-economic roll/financing discontinuities, and compare the ordinary filter in the same risk and exposure budget.

<a id="ge-s010-18"></a>
### 18 · Trend following asset classes

**Original.** Per class, equally average available constituents' daily `ΔZ_i` from 17 and cumulate from zero to get index `B_t`. Apply 17's trend logic and up to six speeds to B, common within a class for each speed, using each tradable member's actual position risk. The input panel included more than 140 instruments, including instruments too expensive or illiquid to trade. Common information, allocation and hedging flows may improve signal-to-noise. The same signal produces correlated positions and can replicate broad beta. T78 reports lower Sharpe than own trend. For a CFD confirmation test, compare an independent peer or leave-one-out index against the target's own signal. Full class construction remains a different data scope.

<a id="ge-s010-19"></a>
### 19 · Cross-sectional momentum

**Original.** From 17–18 define `R_i=Z_i−B_class`. For periods H of 5, 10, 20, 40, 80 and 160 business days, take `E_(H/4)((R_i,t−R_i,t−H)/H)`. T80 scalars `56.1,79.0,108.5,153.5,217.1,296.8`. Cap and choose affordable variations using T83 turnover 120.1/80.6/35.5/17.4/8.5/4.1, then equal-weight and multiply by the corresponding T84 FDM `1.49,1.40,1.30,1.21,1.11,1.00` as shorter horizons drop out. Use fractional spans as specified in the formula, conversion details for a software library are unverified. The book describes excluding the initial zero-residual stretch when the sole class member equaled the index. Use common per-instrument sizing and buffer. It neither fixes exact simultaneous long/short shares nor requires a hedged book. Risk-adjusted relative returns can persist under staggered demand or information transmission. Different volatility levels and a thin group can dominate. T81–86 show weak standalone evidence, especially short horizons and costs.

```text
class_z += mean(delta_z_for_each_current_class_member)
resid = own_z - class_z
for h in allowed_horizons:
    f[h] = cap(scalar[h] * ewma((resid - lag(resid, h)) / h, h/4))
target = size_after_cap_and_combine(f)
```

**Example.** For H=20 the residual rises 2 normalized units, so its unsmoothed daily outperformance is 0.10. If the smoother also reads 0.10, the 20-day scaled forecast is +10.85. **CFD adaptation.** In a two-index group this residual is one-half the normalized price difference against the other index under stable membership. It supplies one relative degree of freedom. Compare a one-leg peer input and a fully costed two-leg relative book as different implementations.

<a id="ge-s010-20"></a>
### 20 · Cross-sectional carry

**Original.** Smooth each market’s raw risk-normalized carry using span 90. Subtract the median across the class at each daily timestamp. Multiply the result by 50 and cap. Use normal sizing and buffer. Raw forecast turnover noted as 2.9 per year. Higher relative carry may separate scarcity or finance compensation from common level effects. Removing common carry also discards much of the documented premium. Median demeaning and position scaling do not guarantee net exposure zero. Needs a broad point-in-time panel of tradeable curves. T87–90.

<a id="ge-s010-21"></a>
### 21 · Breakout

**Original.** On each daily close use the last `h` closes including that close. Let `U` be highest, `L` lowest, `M=(U+L)/2`. Forecast `cap(a_h*E_(h/4)(40*(P_t−M)/(U−L)))`. The raw unsmoothed range contribution runs from −20 to +20 and can act before a new high or low. No extra volatility division on this signal. The normal size denominator still uses risk. T91 for `h=10,20,40,80,160,320` gives `0.60,0.67,0.70,0.73,0.74,0.74`. Use T95 turnover 74.7/35.1/17.4/8.7/4.2/2.0 for the speed screen and equal-weight the retained horizons with T96 FDM `1.33,1.24,1.17,1.10,1.07,1.00`. Zero range has no verified author rule. Stand aside or adopt an explicit missing forecast rule in any future specification. Demand imbalance or delayed repricing can persist near a boundary, and informed news can gap past it. Range churn and occasional outsized winners drive account path. T97 compares single and portfolio, T98 compares trend plus carry substitution.

```text
lo, hi = min(last_h_closes), max(last_h_closes)
if hi > lo:
    range_score = 40 * (close - (hi + lo)/2) / (hi - lo)
    f = cap(scalar[h] * ewma(range_score, h/4))
    combine_size_and_buffer_for_later_execution(f)
```

**Example.** With a 20-day range 100–110 and close 108, raw contribution is +12. If previous smooth is +6, span 5 yields +8. Scale by 0.67 for +5.36. **CFD adaptation.** A completed session subrange, current-range location and crossing of a previously frozen boundary are distinct clock definitions. Benchmark against same-clock signed price change with the same capital and exit. Existing ORB evidence remains closed where applicable.

<a id="ge-s010-22"></a>
### 22 · Value

**Original.** Reuse the normalized residual `R` from 19. Forecast `cap(7.27*E_30(−(R_t−R_(t−1280))/1280))` with five years of 256 business days and a forecast turnover estimate of 8.7. High prior relative outperformers become shorts. Buy laggards and use the standard daily target and buffer. A multi-year anchor may capture overreaction or risk compensation under constrained capital. It is a price-based value proxy with no fundamental fair value input. Two to four years gave broadly similar results in the author's checks. Negative standalone and very few effective samples, T99. Economic anchor and independent horizon argument are required for any short reversal adaptation.

<a id="ge-s010-23"></a>
### 23 · Acceleration

**Original.** For n of 8, 16, 32, 64 use `cap(b_n*(T_n(t)−T_n(t−n)))`, with the inner scaled EWMAC forecasts **uncapped** and n also the differencing lag. T100 scalars `1.87,1.90,1.98,2.05`. Use T103 forecast TO `64.0,34.4,20.9,14.9`, screen by cost, then equal weight remaining and use FDM `1.55,1.37,1.17,1.00` (T105). n=2 and 4 were rejected on cost. Common combine, size and buffer. This asks whether strengthening or weakening trend has information beyond the trend's sign or level. Price drift, abrupt information and changing volatility can all change the input. Differenced noise and whipsaw raise costs. T102/106/107 show weaker standalone results than trend and small portfolio gain on increased turnover.

```text
trend = scalar_trend[n] * crossover_price_difference / daily_point_vol
accel = cap(scalar_accel[n] * (trend - trend_lag_n))
recompute_target_using_daily_sizing(accel)
```

**Example.** EWMAC16 uncapped is +7 today vs +11 16 days ago. With scalar 1.90, acceleration is −7.6 despite the positive trend. **CFD adaptation.** Separate movement in the numerator from movement in the denominator. Demand an increment beyond both trend level and a simple recent-versus-prior return difference after matching turnover. Time compression has no supporting test here.

<a id="ge-s010-24"></a>
### 24 · Skew – A case study

**Original.** On daily percentage returns of the same rolled price series, forecast `cap(a_w*E_(w/4)(−Skew(r_t,…,r_(t−w+1))))`. Windows 60/120/240, smoothing 15/30/60, scalars 33.3/37.2/39.2, and forecast TO 8.5/4.0/1.9. Combine equally among affordable windows with FDM 1.18, 1.10 or 1.00. Trade long negative skew, short positive skew. The standardized third central moment measures asymmetry, `mean((r−mean(r))^3)/(mean((r−mean(r))^2)^(3/2))` before any finite-sample correction. The book says standard skew function. Its exact sample-bias correction implementation is unverified. No second volatility division in the forecast. Daily risk sizing and buffer remain. Lottery preference and constrained supply of crash insurance could sustain the payoff. The absolute rule can also buy equities after a sharp crash, remain structurally short volatile lottery-like markets, or react to an outlier leaving the window. T108 gives horizon sensitivity, T112–113 compare standalone and blend.

```text
raw = -rolling_skew(daily_percent_returns, lookback=w)
f = cap(skew_scalar[w] * ewma(raw, w/4))
allocate_with_ordinary_risk_sizing_and_buffer(f)
```

**Example.** Smoothed negative skew of −0.40 on the 120-day sleeve gives +14.88. It says nothing about whether the account will lose more in its next tail event. **CFD adaptation.** Retain as a state or control first. The comparison needs matched long/short exposure, volatility, signed drift, downside semivariance and recent outliers. Intraday realized skew and historical daily skew are different statistics.

<a id="ge-s010-25"></a>
### 25 · Dynamic optimisation (for when you can’t trade the Jumbo portfolio)

**Original.** Compute fractional target holdings from the full Strategy 11 book, translate into account-notional weights `w`, and fit a discrete position vector `x` with weights `w(x)`. Risk distance is `sqrt((w(x)−w)^T Σ (w(x)−w))`, with `Σ=diag(vol)*rho*diag(vol)`. Appendix B uses a roughly six-month exponential correlation span and 32-day volatility component. Greedy search starts from zero, tries a one-contract step per eligible instrument in its target direction, keeps the best objective reduction and repeats until there is no improvement. The cost-penalized form adds `50*sum_i(abs(x_i−prior_i)*cost_i/C)`. Let T be risk distance between holdings and discrete target. Buffer by trading `round(max((T−0.05*tau)/T,0)*(x_i−prior_i))` if T>0, else keep positions. Units, signs and covariance matter more than nominal asset count. A substitute position can underperform when correlations shift. Moderate turnover at comparable risk can improve lot utilization, with no new alpha. T124 benchmarks $500k dynamic versus static and $50m unrestricted books. The matrix’s E applies to deploying the original broad strategy, not using tracking-error arithmetic as an account control.


<a id="ge-s010-26"></a>
### 26 · Fast mean reversion

**Original and rationale.** A price far from a slowly updating equilibrium may reflect temporary order imbalance rather than new information. A capital-constrained intermediary might demand compensation to absorb it. The rule only observes price and can mistake a permanent price change for a transitory one. Its observed tendency to keep or add risk on a directional move is central to the negative skew. The author describes roughly one to two days of holding. Hourly evaluation stands in for more frequent operation. Canceling orders overnight is part of the order protocol. Positions can remain open.

Use the last completed daily back-adjusted close and earlier closes in `E=E_5(P)`, frozen for the intraday decision interval. Let `p` be the current price in the same frame as E. Use daily `s` and average position A from the common implementation. Chapter footnotes 247–250 tie the risk observation to the previous daily close of the current contract. The target is `round(A*cap(9.3*(E−p)/s)/10)`. Use no 10% buffer. For live inventory `q`, invert the uncapped target to construct prices for one more and one fewer contract:

```text
limit_for(k) = E - k * 10 * s / (9.3 * A)
buy_limit = limit_for(q + 1)
sell_limit = limit_for(q - 1)
```

Translate to raw execution price and tick grid. If the rounded optimum is more than one contract away, use a market order to get to that target. Otherwise place or maintain the two permitted limits, omitting buys if the uncapped forecast is ≥+20 and sells if ≤−20. On a fill, recompute both prices from actual inventory. Cancel outstanding limits at day end. A new session or gap can create a multi-lot market catch-up. The chapter notes that large size can compress multiple order levels within one tick. Exact queue priority, live amend races, ties and feasible execution if one-unit rules exceed a cap remain unspecified. Model them as missing or define them explicitly for an adaptation.

```text
daily_state = last_completed_closes_and_old_daily_risk()
f_raw = 9.3 * (equilibrium - observed_price) / s
optimal = round(A * cap(f_raw) / 10)
if abs(optimal - inventory) > 1:
    cross_to_target(optimal)
else:
    maintain_buy_limit(limit_for(inventory + 1)) if f_raw < 20
    maintain_sell_limit(limit_for(inventory - 1)) if f_raw > -20
recompute_after_confirmed_fill()
cancel_all_limits_at_day_end()
```

**Example.** E=100, s=2 and A=10 give `p=99` a raw forecast of +4.65 and a rounded target of +5. At inventory +5, the one-contract buy for +6 sits at about 98.71 and sell for +4 about 99.14 before tick rounding. At p=97, target +14, so the gap rule crosses for +9 if still at +5. This is sizing arithmetic, without a fill assertion.

**Evidence and testable transfer.** Tables 129–131 use one-hour-lagged fills. A limit buys only when the next sampled price is strictly below the limit, sells only when strictly above, and is modeled at the limit. Commission applies to all fills and spread to market trades. Under this mix the author approximates the cost screen at turnover 45, versus ~140 for the unbuffered naive variant in the chapter discussion. Live small-order rationale depends on sufficient liquidity, capacity and queue. A dealer CFD quote series cannot reconstruct any of those futures fills. A separate aggressive variant can test the underlying directional reversal using quote sides. Compare to a size- and clock-matched simple signed shock fade. Default from policy is abstention where costs and fill semantics are unknown. See [CFD assessment](study-010-applicability.md#fast-execution).

<a id="ge-s010-27"></a>
### 27 · Safer fast mean reversion

**Original and rationale.** Use 26's daily equilibrium and gap. Estimate the sign from 16/64 daily trend. If trend sign and raw fade sign disagree, the desired forecast is zero. This permits dips in uptrends and rallies in downtrends. Apply Strategy 13's `M=EWMA_10(2−1.5*Q)` on daily volatility state. Forecast `cap(20*M*(E−p)/s)` where sign agrees, else zero. Size with A and no position buffer. The allowed-side interior inverse extends 26 by replacing `9.3` with `20*M`. Use the 26 execution model, capping and end-day order cancellation. The author's prose calls for closing an incompatible position when the trend sign changes and holding no new opposite-side position. Treat exact zero, one-lot forced exit timing and invalid passive entries on gate flip as implementation details requiring verification. The ungated inverse does not define an opening order in the forbidden region.

```text
trend = sign(last_daily_ewma_16 - last_daily_ewma_64)
raw_fade = (E - intraday_price) / s
allowed_fade = raw_fade if sign(raw_fade) == trend else 0
f = cap(20 * daily_vol_multiplier * allowed_fade)
target = round(A * f / 10)
maintain_26_execution_with_allowed_inventory_and_scaled_inverse()
```

**Example.** E=100, s=2, p=99, M=0.8, A=10. With a positive trend, forecast +8, target +8 and a buy for +9 around 98.875. With a negative trend the target is zero at the same price. If p recovers to 101 while the trend remains positive, the strategy stays flat instead of shorting. A CFD implementation would need independent account-risk controls during the transition.

**Evidence and testable transfer.** T132–135 and Figure 83. Modeled costs and average drawdown fell, return skew changed, and the reported cross-instrument median Sharpe increased from 0.41 for Strategy 26 (T130) to 0.54 for Strategy 27 (T133). These are separate from the aggregate portfolio figures in T134. The ranked trend multiplier reduces exposure when realized volatility is already high. It cannot protect the book from the first shock or reversal against a slow trend overlay. Source's short sample, commission-only cost disclosure row, assumed passive execution and added-in-analysis risk overlay are direct threats to the result. Compare same-risk pure fade, trend alone, gated fade with no volatility overlay, and trimmed exposure without a gate conceptually. The available discovery window is shorter than the literal ten-year denominator without authorized older warm-up or a different preregistered method.

<a id="ge-s010-28"></a>
### 28 · Cross instrument spreads

**Original and rationale.** Construct `S=R*P_a−P_b` from additive adjusted futures. Economically related but distinct instruments can share a large common price driver and retain slope, sector or relative scarcity exposure. The book trades **trend and carry** on that relative price. It provides no fitted mean equilibrium or intraday convergence trigger. To hedge the movement of b with a single regression, the variance-minimizing weight is `rho_ab*s_b/s_a`. The chapter prefers a symmetric relative-risk heuristic `R=s_b/s_a` for positively related instruments, generally averaged over the last ten years (available history when shorter), rounded to a simple ratio or set by convention. For the US rate illustrations, the book also weighs duration logic because the estimation era was unusual. Use fixed ratios during a run. Re-estimation changes transaction costs and attribution.

Resolve signed synthetic units `n = (f/10)*C*w*IDM*tau/(16*s_S*m_b*FX_b)` with `s_S=SD(ΔS)`. If using component point changes, `s_S²=R²*s_a²+s_b²−2*R*rho*s_a*s_b`. Hold quantities `(R*m_b*FX_b/(m_a*FX_a)*n, −n)`. Buffer the b position at 10% of its average synthetic size. If b trades to the nearest boundary, calculate the corresponding rounded a target. Execute both legs as close together as possible. The published test uses EWMAC16 on S or carry60, with synthetic spread slope from contemporaneous raw inner/outer expiry pairs. For carry, take `(S_near−S_far)/(month_gap/12)/(16*s_S)` where endpoints are the spreads made from the near and far versions of the two contracts, with one endpoint the held spread. Use span 60, then normal carry scaling/cap. Same spacing and synchronized rolls make the slope interpretable. Chapter 28 flags mismatched roll distortion. Example default annual risk 10%. Four units of the minimum executable integer bundle supply a practical granularity floor, distinct from margin or adverse excursion.

```text
ratio = fixed_economic_or_past_vol_ratio_for_pair
synthetic_price = ratio * adjusted_a - adjusted_b
synthetic_risk = daily_point_vol(changes(synthetic_price))
forecast = ewmac16_forecast(synthetic_price, synthetic_risk)
signed_b = buffer_short_leg_and_determine_trade(forecast)
signed_a = round(-signed_b * ratio * point_value_b / point_value_a)
reconcile_and_execute_both_legs(signed_a, signed_b)
```

**Example.** With equal dollar point values of $10, R=2 and daily point vol of S=1.5, five synthetic units hold +10 a and −5 b. A Δa=+3 and Δb=+5 earns $50 gross. Hypothetical costs $1.50 per physical lot per side cost $45 round trip, leaving $5 under simultaneous fills. A one-point adverse move in b before that leg fills changes economics by $50. Low spread volatility can imply excess gross gearing and narrower distance to loss limits. See T145–154 for rate evidence, including weaker Sharpe than most outright controls.

**CFD adaptation.** A residual convergence test needs an independently justified anchor, fresh executable bids/asks and opposing later changes. A delayed reaction test predicts the later move of a single target given peer motion. Neither follows from applying trend to a synthetic pair. US100–US500 offers a coherent common-equity contrast with time-varying tech beta. EURUSD and GBPUSD can isolate a units-consistent EUR/GBP cross exposure, making a direct-cross benchmark critical if available. A high sample correlation alone is insufficient.

<a id="ge-s010-29"></a>
### 29 · Cross instrument triplets

**Original and rationale.** Hold wings a and c versus short body b, with synthetic price `S=X*P_a+Y*P_c−P_b`. The book proposes separate half-hedges `X=rho_ab*s_b/(2*s_a)` and `Y=rho_bc*s_b/(2*s_c)` or simple half-volatility ratios, then round or use economically standardized ratios. This heuristic does not estimate a joint covariance optimum. Use 28's account-value conversion and synthetic risk sizing for b and add `Y*m_b*FX_b/(m_c*FX_c)*n` to the hedge. Include both wing-body covariances and wing-wing covariance in risk or estimate it from held-composition `ΔS` directly. Matching three integer legs can multiply the capital floor. Chapter tests US yield X/Y 1.5/0.25, soy crush 0.5/3.0 and oil crack 6/6. The corresponding physical wing units per b are 0.75/0.25, 0.25/0.25, and 1/7,1/7 as reported in T159. Use 28's EWMAC16 or carry60 and b-driven matching. Same sign orientation on each maturity bundle for carry.

```text
p = X * adjusted_a + Y * adjusted_c - adjusted_b
units = relative_value_risk_size(signal_on(p), daily_vol(changes(p)))
signed_b = -units
signed_a = units * X * point_value_b / point_value_a
signed_c = units * Y * point_value_b / point_value_c
check_executable_bundle_residual_before_trading_all_legs()
```

**Example.** Equal dollar point value $5, X=Y=0.5 and +4 synthetic units give +2 a, −4 b, +2 c. If a and c each gain 1 point and b gains 0.5, the gross gain is $10. Eight physical lots at $1 per lot on each side cost $16 round trip. A positive residual move gives a $6 net loss even before legging. T161–162 show material retained outright correlation for soy and oil triplets, so the third leg must earn its spread and execution risk. The example FTMO universe lacks the commodities and rate curves directly represented. A third FX pair may add a new macro exposure rather than supply the missing wing. The only worthwhile CFD question is incremental hedge improvement or prediction relative to the strongest two-leg and one-leg baseline.

<a id="ge-s010-30"></a>
### 30 · Calendar trading strategies

**Original.** The same futures underlying trades across expiries. Use `S=P_a−P_b` for a spread or `S=0.5*P_a+0.5*P_c−P_b` with chronological expiries, same multiplier, FX and synchronous rolls. The latter integer package is +1/−2/+1 per two synthetic units. The book's T163 specifies Eurodollar eighth/tenth/twelfth quarterly, WTI second/eighth/fourteenth monthly, VIX third/fourth for a spread and second/third/fourth for a triplet. Roll all legs at the same time. Run EWMAC16 in price points or carry60 from earlier/later packages as in 28, same annual vol scaling and example 10% risk target. The near-package substitution matters where one contract recurs between adjacent packages. Exchange combination quotes may reduce leg exposure. Package quote point value and commission must be taken in actual contract units. Lower residual volatility increases leverage and normalized costs. Curve slope or curvature changes after supply, rate or volatility shocks can erase months of apparent relative stability. Most combinations lose or have weak Sharpe, T165–168.

**Example and pseudocode.** With expiry prices 100, 103 and 108, spread S is −3 and triplet S is +1 for the stated leg ordering. Record changes in these values after synchronously back-adjusting each traded expiry slot, estimate risk in points, then run `signal = ewmac16(S)` or `carry60(near_package_raw - held_package_raw)` with time and volatility scaling. Convert target to contracts and require the complete package. This instrument and execution are absent in the intended cash-CFD feed. The contracts used in the Eurodollar example are historical.

## Edition discrepancies

These issues affect exact reproduction. The operative descriptions above follow the chapter’s repeated definition, signed arithmetic or named table where evidence is clear. Verify companion implementation before asserting numerical parity.

| Location | Printed issue and supported handling |
|---|---|
| 3, cost image 84 and 9/10/21/23/26 speed-limit image formulas | Image 84 repeats holding cost twice. The surrounding formulas and example add holding and transaction cost. Some later displayed speed-limit shortcuts subtract `rolls*c` even though the earlier convention charges two physical trades. Use two physical debits in execution, label the literal screening shortcut if replicating it, and verify author code for the backtest's exact eligibility. |
| 7, equation image 137 | The displayed 64−16 expression conflicts with the chapter's 64/256 rule and the prior derivation. 64−256 is the supported reading. |
| 8 and 28, images 147 and 337 | A no-trade inequality prints upper ≤ current ≤ lower. In 28 the buy quantity also names the upper bound. The surrounding logic trades to the nearest boundary, so lower ≤ current ≤ upper and buying below the range targets the lower bound. |
| 15, image 207 | Expresses a one-year mean as inclusive of lag 256 through t but divides by 256. Document rolling observation count and seasonal offsets. A normalized 256-observation mean is an interpretation, not verified software behavior. |
| 18, image 221 | Uses notation 0 through j and divides by j, while prose specifies an equal mean of available constituents. Normalize by number of included returns. |
| 24, Table 113 | Caption refers to acceleration, while column heads, narrative and numbers identify skew. |
| 26–27, image 266 versus trading plan images and image 287 | Image 266 starts equilibrium with the prior day close. Plan images and 287 show current t with ambiguous daily/intraday labeling. 26's prose and footnotes definitively require the last available **daily** close and 27 inherits that method. Updating equilibrium with the intraday trigger price would alter the signal and break the quoted inverse unless explicitly rederived. Image 277 prints −12 in a line with the numerical result for the new −14 target. The signed inverse gives the latter. The next-hour timing is explicit in footnote 252. |
| 26, earlier-order prose and 25/28–30 cost images | The first description in 26 reverses bid and offer for market orders. Other book examples and the meaning of spread cost confirm ask for buys, bid for sells and a nonnegative half-spread. Several later diagrams show bid minus offer while working examples use positive cost magnitudes. Convert legs directly to account currency before summing. |
| 30, T163 versus nearby WTI prose, image 406 and T168 | WTI prose says second/third/fourth, but T163 and later discussion use wider spacing. Retain the table configuration as the reported test locator, with exact code unverified. Image 406 puts half-weight on the current middle contract in the earlier-versus-current formula. The defined package and the corresponding further-curve formula use a full negative middle weight. T168 prints +0.1% for WTI cost. |

[Evidence matrix](study-010-strategy-matrix.md#published-evidence-ledger) · [Astra mechanism pool](study-010-astra-handoff.md)
