# 01 · Gold recovery after one side of the quote withdraws

**READY for discovery preregistration.** One trade at most per New York weekday. The question is whether traders demanding immediacy leave a temporary concession *after both sides are once again quoted tightly*. A dealer who reduces its bid can induce others to mark both prices down. If the initiating seller finishes, inventory holders can earn a rebound. The symmetric argument applies to a withdrawn offer. A small trader can cross the restored spread without posting size or forecasting a queue. The buyer of immediacy ultimately pays only if subsequent executable prices recover enough. Neither the dealer, an executed sale nor its motive is visible on this feed.

## Prediction and observation

Use only XAUUSD UTC millisecond bid/ask quotes and the existing provisional gold calendar, interpreted in America/New_York. The formation interval is [09:30,10:00). Decide once at 10:00 and request liquidation at noon. Relative to the pre-withdrawal midpoint, predict a positive signed *future* move toward that reference from the delayed fill. Larger remaining displacement relative to round-trip friction should imply greater dollar recovery at fixed ounces. A full retracement is unnecessary. The two-hour endpoint asks whether a concession can still be monetized after the fast quote bounce. The price may have recovered much earlier, leaving mostly unrelated risk by noon.

Let B, A, M=(A+B)/2 and S=A−B refer to original quotes in USD/oz. Use ORB-COV-001's exact weekday/closure and formation readiness, including first/last tick within 10 seconds of the boundaries and maximum internal gap 60 seconds. Among adjacent quotes i−1,i **both inside formation**, with elapsed time in (0,10s] and positive spreads, identify:

- Bid withdrawal if the ask is unchanged, B falls, and S_i ≥ 2 S_prev. Assign d=+1.
- Offer withdrawal if the bid is unchanged, A rises, and S_i ≥ 2 S_prev. Assign d=−1.

Use equality on native source-price precision. Doubling means the new concession on one side is at least one original spread. Select the event with the largest absolute expansion S_i−S_prev in dollars, earliest on ties. The selection uses no post-10:00 quote. Let 0 denote its **preceding** quote and D the last quote strictly before 10:00. Require S_D ≤ S_0, positive S_D, and a displaced *whole market*: A_D < B_0 for d=+1, B_D > A_0 for d=−1. Set u=d(M_0−M_D). For an explicit half-recovery economic screen use

    h = 2 S_D + 2(0.10) + 2(7/100) + 2(0.01)      USD per oz
    strength = 0.5 u / h
    enter only if strength > 1

Here h is the **planning** stress spread at both ends assuming unchanged width, two slips, per-oz fees and two ticks of rounding allowance. Half-recovery is a deliberately demanding scenario, not an estimated recovery fraction. Neither h nor u is credited to P&L. The largest event is binding even if a smaller one would qualify. Holding the two endpoint midpoints fixed while changing which quote side moved first can switch the trade off or change its reference. HYP-002 would see identical endpoints. No opening-range crossing enters the rule.

## Order and failure policy

Use one 0.10 lot position (10 oz), fixed on USD 100,000, no compounding, additions, re-entry, price stop or take-profit. Time is the sole post-entry invalidation for this mechanism probe. Planned holding is at most two hours before exit latency, realized exposure is uncapped across missing exits. A time-only trade at this size is a discovery measurement. The independent account controls and news/calendar gates in the [execution contract](DATA_AND_EXECUTION_FEASIBILITY.md) and [funded assessment](FTMO_APPLICABILITY.md) are integral. The original quotes define the signal for both scenarios.

```text
on each scheduled morning start with an empty event accumulator
for consecutive formation quotes in provider order:
    update formation readiness and the single largest qualifying withdrawal
at 10:00 using only strictly earlier quotes:
    if calendar, readiness, withdrawal, returned width, whole-market or strength check fails: record reason, flat
    otherwise submit d once using common market-order rules
    expire unfilled entry at readiness + 30s inclusive (and before 11:00)
if filled: mark each quote, request exit at 12:00, retain first eligible liquidation or unresolved exposure
write all benchmark arms, weekdays and abstentions
```

## Invented trade tickets

All prices below are USD/oz. Each example assumes clean clocks, calendar permission, no intervening larger event, an on-grid fill at the first eligible quote, and no price change during latency. Base uses 250 ms, $0.05/oz adverse per leg and $0.35 per fill. Quantities are fixed by the common lot grid. The exit pair is the raw bid/ask at the eligible noon fill.

| Ticket | Pre-event → withdrawal → last strict-prior quote | Signal and position | Entry → exit executable fills | Net USD |
|---|---|---|---|---:|
| Long | 2000.00/2000.20 → 1999.20/2000.20 → 1998.00/1998.20 | Bid withdrawal, u=2.00, h=.76, strength=1.316. Buy 10 oz | 1998.00/1998.20 pays 1998.25. At 1999.50/1999.70 receive 1999.45 | 10×1.20−.70 = **11.30** |
| Short | 2000.00/2000.20 → 2000.00/2001.00 → 2002.00/2002.20 | Offer withdrawal, u=2.00, strength=1.316. Sell 10 oz | 2002.00/2002.20 receives 2001.95. At 2000.50/2000.70 pay 2000.75 | 10×1.20−.70 = **11.30** |
| Losing long | Same formation as long | u=2.00, strength=1.316. Buy 10 oz | Pay 1998.25. At 1996.80/1997.00 receive 1996.75 | 10×(−1.50)−.70 = **−15.70** |
| Flat | Same initial bid withdrawal, final 1999.20/1999.40 | u=.80, h=.76, strength=.526. Zero lots | No order, fees $0 | **0** |

At the invented $.20 spread, the base/stress break-even midpoint moves before delay/grid are $.37/$.74 per oz. For the long illustration to earn $2.50 on the trade at base needs $.62/oz before extra delay/grid. The research hurdle applies across *all days* above a benchmark. For example, at 10% active days and an equal long/short split, only 5% of weekdays can differ from the matched-long arm. Those short days would have to contribute more than $50 each in mean paired advantage just to exceed $2.50 per weekday. Common fixed fees cancel in that contrast, so absolute stressed net is a separate necessary test.

## Evidence, benchmarks and ways to lose

Carver’s Strategy 26 is a published fast futures mean-reversion comparator. Its hourly trading design and assumed passive execution offer the trader different economics from crossing a restored gold quote twice. Khandani and Lo’s analysis of U.S. equities around the August 2007 quant drawdown supplies a different warning. A liquidity provider could suffer losses as other inventories were unwound at the same time. Neither source identifies the participant behind a withdrawn XAUUSD quote. [Carver implementation card](../../encyclopedia/study-010-strategy-cards.md#ge-s010-26) · [Khandani and Lo](https://web.mit.edu/~alo/www/Papers/august07b_2.pdf)

Heston, Korajczyk and Sadka observe adjacent half-hour reversal in 1,715 NYSE-listed common stocks during 2001–05, including quote-side checks. Their longer-lag portfolio trading analysis measures effective-spread costs. Neither that portfolio nor its execution model measures this gold sequence. Harris explains dealer inventory and adverse selection. The competing story is stronger-than-usual news or a provider switching liquidity sources. The stable price has changed, and the dealer is correct to withdraw. The most relevant local counterexample is the closed half-hour fade, with aggregate modeled friction greatly exceeding gross proceeds. Its results constrain any generic recovery story. No independent replication of this exact state, event frequency or gold net return was located. [Authors' paper, §§I–III](https://arxiv.org/abs/1005.3535) · [Harris](../../encyclopedia/study-001.md) · [Execution transfer of Carver 26/27](../../encyclopedia/study-010-strategy-cards.md) · [HYP-002](../../HYP_002_RESULTS.md)

Primary is the same-opportunity long. Also compare the opposite of the ordinary opening-half-hour return on the *same* entry times, signed-placebo and flat. For a state ablation, independently construct a reference from the largest absolute adjacent midpoint change across both sides moving in the same direction in formation, earliest tie, elapsed ≤10s. Set d opposite that change, then apply identical end-width, displacement, strength and trading rules. Run that arm on all days, including days when only it trades. Use the prespecified exposure matching in the [validation plan](VALIDATION_PLAN.md). If generic reversal achieves the same result or there are too few discordant observations, there is no evidence for the withdrawal-specific premium. Reject advancement on failed net, risk, robustness or incremental gates. An unresolved book meaning, sub-second recovery before entry, disappearance of the effect in executable marks or profits confined to shock announcements defeats the commercial case.
