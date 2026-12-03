# OHLC Screen 30 — archived batch outcome (separate adapter)

Recovered from the operator's archived uncommitted report `GoldEdge-ohlc-run/docs/research/OHLC_SCREEN_30_RESULTS.md` in `local/backups/final-cleanup-20261203-033456/retired-worktrees.zip`. Historical record, not runnable instructions. Distinct from the [manual intraday screen](OHLC_SCREEN_30.md#completed-exploratory-screen--2026-12-03). Do not combine as independent evidence or select the more favorable adapter.

- Budget `OHLC-SCREEN-30-V1`; freeze commit `2ad4c15`; adapter `1e767a9`; attempt `b4ddae96-9e26-4733-98eb-572de8d75982`.
- Private output `local/ohlc-screen-30/run-001`. Archived report states report SHA-256 `16a81c974320a1bfe06f452e77b9c9751e1f287781f44040dd48de2b10855ccb`, leaderboard JSON SHA-256 `7a4c8eadae4a1e22259aee2df3ca62766134f82748892e0e46d1ceeaffdb44b3`, verification of 30 checkpoints/output hashes/registry/equity/cost reconciliation, eight targeted synthetic tests and 345 passed/one skipped full regression. The operator subsequently recomputed both artifact hashes locally and they matched these historical fingerprints exactly. The consolidated registry SHA-256 also matched its original reconciliation fingerprint, and `git cat-file -t 1e767a9` confirmed the historical adapter commit is available locally. This establishes artifact identity and registry preservation, not a new independent verification of the individual registry row, checkpoint reconciliation or replay equivalence. No market rerun.
- 28 completed, two coverage-blocked, seven positive base, one positive stress, no advancement. No terminal unresolved position reported. Daily gold had 1,769 of 1,826 accepted rows under the exploratory coverage proxy.
- Sole stress-positive OHLC30-28: eight trades, +$12.01 base, +$3.22 stress, $0.40/trade, −0.0081 R/trade, zero uplift versus matched long. Failed frequency and annual consistency. OHLC30-22 had 106 trades, +$262.45 base, −$412.99 stress, +$728.86 stress uplift. OHLC30-27 led fallback ranking but lost $19.54 stress on 31 trades.
- OHLC30-24/25 blocked for missing comparable historical CFD cash-adjustment records. OHLC30-26 had 43 signals and zero entries because the frozen momentum lookback first permitted a 30-minute decision at the last scheduled bar's open.
- Exact fill order, dated financing, cash events, news and account limits unverified; unknown intrabar exit times use bar-close observation time for daily carry. Discovery-only modeled returns, not evidence of FTMO readiness.

## Recovered leaderboard

Rank is the archived frozen fallback ordering, not the manual batch ordering. USD net and uplift; stressed observed-bar drawdown proxy. Blank cells indicate blocked trials, not zero losses.

| Rank | Trial | Market | Stress trades | Base net | Stress net | Stress uplift | Stress drawdown |
|---:|---|---|---:|---:|---:|---:|---:|
| 1 | OHLC30-27 | US100 M30 | 31 | 128.71 | -19.54 | -154.39 | 404.99 |
| 2 | OHLC30-16 | XAUUSD M15 | 69 | 147.90 | -277.51 | 91.06 | 862.78 |
| 3 | OHLC30-22 | US100 M15 | 106 | 262.45 | -412.99 | 728.86 | 1077.53 |
| 4 | OHLC30-10 | XAUUSD M15 | 46 | 30.92 | -279.97 | -600.99 | 518.85 |
| 5 | OHLC30-23 | US100 M30 | 144 | -398.30 | -1591.02 | 2293.81 | 2154.99 |
| 6 | OHLC30-06 | XAUUSD D1 | 9 | -39.72 | -146.00 | 9.40 | 247.65 |
| 7 | OHLC30-12 | EURUSD M15 | 48 | -396.17 | -696.68 | -263.13 | 841.35 |
| 8 | OHLC30-02 | US100 M30 | 468 | -1154.26 | -5144.57 | 37.66 | 6100.07 |
| 9 | OHLC30-05 | US100 H1 | 274 | -2101.59 | -3947.23 | -600.04 | 4337.57 |
| 10 | OHLC30-14 | US100 M15 | 341 | -3140.04 | -5369.94 | -984.63 | 5455.25 |
| 11 | OHLC30-28 | XAUUSD D1 | 8 | 12.01 | 3.22 | 0.00 | 31.87 |
| 12 | OHLC30-03 | XAUUSD D1 | 6 | -2.30 | -40.52 | -98.97 | 200.00 |
| 13 | OHLC30-18 | EURUSD M15 | 39 | 0.29 | -220.76 | 637.21 | 616.69 |
| 14 | OHLC30-11 | US100 M15 | 160 | -718.52 | -1502.57 | -149.73 | 2030.94 |
| 15 | OHLC30-07 | XAUUSD M15 | 201 | -1078.46 | -2716.29 | 205.86 | 2887.75 |
| 16 | OHLC30-21 | XAUUSD M15 | 91 | -964.43 | -1844.80 | -69.87 | 1914.72 |
| 17 | OHLC30-17 | US100 M30 | 161 | -1820.50 | -3069.84 | 1495.36 | 3734.81 |
| 18 | OHLC30-01 | XAUUSD M30 | 309 | 30.59 | -2941.05 | 878.48 | 3461.60 |
| 19 | OHLC30-13 | XAUUSD M5 | 110 | -750.30 | -1851.01 | -408.96 | 1875.72 |
| 20 | OHLC30-29 | US100 M15 | 246 | -916.98 | -2403.67 | 0.00 | 2456.37 |
| 21 | OHLC30-04 | XAUUSD H1 | 282 | -1721.09 | -4200.43 | 1796.56 | 4351.10 |
| 22 | OHLC30-20 | US100 M30 | 164 | -1060.16 | -2349.09 | 1408.26 | 2567.84 |
| 23 | OHLC30-19 | XAUUSD M30 | 49 | -962.54 | -1481.47 | -344.72 | 1581.72 |
| 24 | OHLC30-15 | EURUSD M15 | 122 | -1321.36 | -2091.34 | 221.59 | 2112.34 |
| 25 | OHLC30-08 | US100 M15 | 393 | -4628.37 | -8151.74 | -1994.24 | 8467.47 |
| 26 | OHLC30-09 | EURUSD M15 | 298 | -2539.47 | -4542.02 | -29.03 | 4561.82 |
| 27 | OHLC30-30 | US100 M30 | 206 | -1819.39 | -2988.77 | 0.00 | 2988.77 |
| 28 | OHLC30-26 | XAUUSD M30 | 0 | 0.00 | 0.00 | 0.00 | 0.00 |
| 29 | OHLC30-24 | US100 M5 | — | — | — | — | — |
| 30 | OHLC30-25 | US100 M15 | — | — | — | — | — |

The two adapters have material implementation and coverage differences. Their disagreement is a reproducibility limitation, not an invitation to rerun or choose favorable outputs. If ever needed for a separately authorized future use, inspect the preserved adapter and input provenance without opening protected partitions. Both original advancement decisions remain closed. The original archive and private artifacts remain authoritative.
