# 03 · EURUSD continuation through standing order clusters

**CONDITIONAL.** A price-contingent stop converts to an urgent market order when reached. If protection orders cluster just beyond salient FX prices, crossing a half or whole cent can release a wave of orders with the same sign. The seller of this opportunity is the hedger or speculator whose priority becomes completing an exit. Anticipatory traders can absorb the wave or push it earlier. Take-profit and limit orders at the same levels can produce a barrier instead. Small aggressive size helps only if residual demand continues *after* a fresh two-sided crossing and delayed entry. The strategy never needs to know an individual trader's stops.

## Observable prediction

Target EURUSD alone, 08:00–09:00 Europe/London. London opening activity provides potential interactions with standing orders. The particular half/whole-cent level is known before the day begins. The blocked London handoff measures agreement of other currencies at 07:00 and 08:00. This specification uses no peer, prior-hour return, synchronization or handoff score. It predicts continuation only after the **entire quoted market** crosses a fixed numerical level. A crossing of an equal-spaced displaced grid is the main economic counterfactual. This test needs a fresh single-series timing qualification with all years intact.

At minute marks k=08:00,...,09:00 use the last native quote strictly before k, age ≤10s. No backward or forward imputation. For consecutive minute marks (p,k) with valid positive spreads, search levels G={j×0.00500 : j positive integer} using exact decimal source units. Long if A_p < L < B_k, short if A_k < L < B_p. Equality and straddles fail. Ignore multi-level jumps as ambiguous, retain reason. Require S_p and S_k ≤.00020 (2 pips, proposed guard against an expensive touch). At the **first** unique crossing satisfying these conditions consume the day, even if a calendar veto or missing fill prevents a position. No previous minute is substituted if a mark is stale. Define strength e as (B_k−L)/S_k for a long, (L−A_k)/S_k for a short. The prediction changes from absent at a mere touch to signed at confirmed penetration. Once the whole book is across, greater overshoot need not imply more remaining orders. No sizing or trade selection by e. Report e descriptively and keep the sign test binary.

On $100,000 use fixed .10 lot × 100,000 EUR/lot = 10,000 EUR or $1/pip. A market order follows the decision and expires 30 seconds after readiness. Liquidation request is 30 minutes from actual entry fill. Permit one trade per day with a time exit only. The economic invalidation is absence of continued net movement over those 30 minutes. A gap can extend actual exposure beyond nominal expiry. Blocking funded news and scheduled closures is mandatory for advancement. [Common execution and restrictions](DATA_AND_EXECUTION_FEASIBILITY.md) · [FTMO controls](FTMO_APPLICABILITY.md)

```text
for each weekday, build as-of quotes at the 61 specified London marks
for k from 08:01 through 09:00 inclusive in chronological order:
    if adjacent marks are invalid or too wide: continue
    enumerate strictly interior grid levels using the two executable sides
    if exactly one level satisfies one crossing direction:
        consume opportunity; send eligible direction once if policy permits; break
if filled: mark every ordered quote, request exit at entry_fill_time + 30 minutes
keep delayed exits and all no-cross, missed, wide, news and unresolved days
```

## Invented trade tickets

All four cases use the 1.10000 level, valid clocks, first qualifying crossing, no delay movement, .00001 price grid. Commission scenario $2.50/lot/side, $0.25 per fill, with .00002 adverse slip each way. Each ordered bid/ask below shows an available quote. Marks and entry quote can differ under the actual replay.

| Ticket | Previous → current mark and calculation | Market fills at .10 lot | Net USD |
|---|---|---|---:|
| Long | 1.09982/1.09990 → 1.10010/1.10018. Old ask < L < new bid. e=.00010/.00008=1.25 | Buy 1.10020. Exit 1.10110/1.10118, sell 1.10108 | 10000×.00088−.50 = **8.30** |
| Short | 1.10010/1.10018 → 1.09982/1.09990. New ask < L < old bid. e=1.25 | Sell 1.09980. Exit 1.09882/1.09890, buy 1.09892 | 10000×.00088−.50 = **8.30** |
| Losing long | Same upward crossing, e=1.25 | Buy 1.10020. Exit 1.09940/1.09948, sell 1.09938 | 10000×(−.00082)−.50 = **−8.70** |
| Flat | 1.09982/1.09990 → 1.09998/1.10006. The new bid is below L | Zero lots, no fee | **0** |

At an invented 0.8-pip spread the two-way midpoint hurdle is 1.7 pips base or 3.4 pips stress before delay and grid. A statistically visible fraction of a pip after a crossing would lose money. At 20% active weekdays, even 3.4 pips gross on each active day would merely cover this example's stressed cost. At $1/pip, a +$2.50/all-weekday advantage additionally requires $12.50 paired uplift per active day at that frequency. This high burden is one reason the strategy ranks third.

## Evidence and rejection

Osler analyzes Reuters USD/DEM, USD/JPY and GBP/USD minute quotes, 09:00–16:00 New York, Jan 1996–Apr 1998. Crossing and bouncing at levels have different ex-post paths from 15 minutes to hours. The bank order sample (Aug 1999–Apr 2000) includes euro-dollar and supports different stop and take-profit locations. These are associations with historical quote changes and customer instructions. The published excess-movement quantities are comparisons between event categories, not a net return after a delayed retail entry. A clustered stop need not execute on a broker's displayed level. [NY Fed study and original paper](https://www.newyorkfed.org/research/staff_reports/sr150.html) · [Order-level evidence](https://www.newyorkfed.org/research/staff_reports/sr125.html)

Lallouache and Abergel study 100 ms EBS book/deal snapshots for EUR/USD and USD/JPY, August 2010–July 2011 and January–March 2012, during 08:00–18:00 London. Their data span the March 2011 tick-size reduction. Old increments can attract liquidity, and orders can gain priority by improving one tick. Their order-book clustering is at a different scale and suggests a rival explanation for frequent touches. There is no 30-minute, spread-paid validation of our half-cent rule in that paper. Source access here covers institutional sample/method excerpts and abstract, without underlying orders. Independently validated modern London EURUSD net results for this rule are unknown. [Authors' study](https://arxiv.org/abs/1307.5440) · [GoldEdge on horizontal barriers and observability](../../encyclopedia/evidence.md)

Compare identical-clock long, flat and sign placebo. Same-day sign of the preceding minute at a full crossing is **identical by construction** to the signal. Beating an always-long benchmark alone could therefore just rediscover one-minute momentum. Run the otherwise identical crossing strategy independently on G+.00250 (25/75 pip offsets), one trade maximum. Match clock, sign, spread and pre-cross move using the [fixed comparison rule](VALIDATION_PLAN.md). Reject the cluster interpretation if ordinary crossings have equal or stronger executable follow-through, if only immediate quote marking moves, or if gap/news days carry the effect. Sparse crossings, poor matched support or insufficient annual minute/exit coverage make the test inconclusive. The primary FX handoff stays closed to execution regardless of this outcome.
