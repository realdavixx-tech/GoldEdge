# Phase 0 | First historical results

**Decision on 28 November 2026.** Keep XAUUSD, EURUSD, US500 and US100 eligible. The historical screen obtained 62 of 80 scheduled instrument-hours. Only 6 of 20 dates passed the same acceptance rules for all four instruments. The preregistered minimum was 12. Selection is inconclusive. No trades, broker accounts or order submissions were involved.

## Fixed-session comparison

| Market | Hours retrieved / 20 | Hours passing QA | 5-min RMS (bp) | Base cost / move | Stress cost / move | p95 spread (bp) | Opposite-sign 5-min pairs |
| --- | --- | --- | --- | --- | --- | --- | --- |
| XAUUSD | 16 | 16 | 5.99 | 37.2% | 92.1% | 2.39 | 55% |
| EURUSD | 16 | 16 | 2.66 | 12.5% | 61.9% | 0.34 | 70% |
| US500 | 15 | 7 | 9.71 | 15.1% | 40.1% | 1.55 | 55% |
| US100 | 15 | 13 | 13.41 | 10.8% | 29.1% | 1.37 | 50% |

Scheduled dates span 2017–2021 from 15:00 to 16:00 UTC. Hourly measurements receive equal weight on the 6 common eligible dates. Results are conditional on those dates and can be biased toward unusually active hours. Each cost ratio uses that hour's median modeled round-trip cost divided by its five-minute RMS movement. Base includes published spread and adverse quote movement following an assumed 250 ms delay. Stress doubles both and adds a hypothetical 1 bp fee. The p95 spread column reports the median of each hour's p95; the sign statistic excludes zero or missing successive nonoverlapping returns. It is exploratory and gives no estimate of net trading performance.

**Common eligible dates:** 2018-11-06, 2019-05-07, 2019-08-06, 2019-11-05, 2021-05-04, 2021-08-03.

The screen processed 640,101 original historical ticks in the scheduled study, plus 62,411 in the separate source pilot. Study hours missing at source retrieval: 18. Retrieved hours failing the fresh-mark, return or round-trip thresholds: 10. Simulated quote arrivals expire after five seconds. A sparse event-driven feed can fail this test even where resting quotes might have been tradable. The one-hour file ends before any later quote at its closing boundary, adding one structural expiry. All data-quality failures stay in the released result rows. A rate limit interrupted the first acquisition; the journal preserves the partial attempt.

## Single-hour pilot | 4 June 2019, 14:00–15:00 UTC

| Market | Median round-trip spread (bp) | 5-min RMS (bp) | Cost / move |
| --- | --- | --- | --- |
| XAUUSD | 2.31 | 7.83 | 31.7% |
| EURUSD | 0.22 | 6.24 | 5.3% |
| US500 | 1.66 | 9.82 | 20.5% |
| US100 | 1.51 | 13.53 | 12.7% |

This separate engineering check used a different hour. It shows how sensitive the comparisons can be to time and activity. Its four quote streams are retained as distinct source identities; none supplies an FTMO fill record.

## Paired comparisons

| A minus B | Median paired cost difference (percentage points) | Complete two-date blocks | Primary Holm p | Year sensitivity Holm p |
| --- | --- | --- | --- | --- |
| EURUSD minus US100 | +1.3 | 1 | 1.000 | 1.000 |
| EURUSD minus US500 | -5.5 | 1 | 1.000 | 1.000 |
| US500 minus US100 | +6.0 | 1 | 1.000 | 1.000 |
| XAUUSD minus EURUSD | +21.9 | 1 | 1.000 | 1.000 |
| XAUUSD minus US100 | +28.1 | 1 | 1.000 | 1.000 |
| XAUUSD minus US500 | +22.1 | 1 | 1.000 | 1.000 |

Each row compares normalized base costs on the same dates. Positive differences mean A consumed a larger fraction of its own typical move than B. The primary sign tests had 1 complete two-date block(s). The prespecified minimum was six. When the sample falls below that minimum the p-values are diagnostic only. The six adjusted p-values belong to a single family. A high p-value with so few blocks cannot establish equivalence.

## Next decision

Preregister a larger, session-stratified calendar with a separately defined final spread calibration sample. Check the provider's historical update cadence for US500 against an independent quote source. Capture four matched FTMO demo streams and account specifications. Estimate realistic all-in costs and risk-sized lot granularity per symbol, including stress. Commit the acceptance thresholds and collection size before inspection. Research can advance multiple instruments or none. No change to the thresholds above will retroactively qualify a market.

**Evidence files.** The snapshots in experiments/results contain source URLs, input checksums, per-hour metrics, exclusions and attempt IDs. The SQLite registry records the original design, retries, outcomes and environment. See docs/MARKET_SELECTION.md for calculation details and primary sources.
