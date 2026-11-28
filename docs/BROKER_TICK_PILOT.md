# BROKER-PILOT-001 | Prospective engineering acquisition plan

Registered in Git before acquisition, 2026-11-28. This is an engineering pilot, not a market-selection or strategy experiment.

- Keep the original 2024–2026 lockbox sealed. Do not acquire or inspect December price series for calibration. Prospective pilot starts 2027-01-04 15:00 UTC and ends 16:00 UTC (16:00–17:00 CET). Fixed window chosen to overlap the earlier historical screen's UTC hour, not on observed outcomes.
- Request all ticks for XAUUSD, EURUSD, US500.cash and US100.cash, from the same half-open UTC window. Capture allowed only from 2027-01-04 16:05 UTC until 2027-01-06 16:00 UTC. The endpoint may be inclusive in the API; retain boundary rows but exclude them from in-window QA. No automatic retry, no replacement date selected on outcomes. Every manual attempt has a unique directory; retain failures too.
- Guard connected USD FTMO-Demo account, terminal trading disabled and external Python trading disabled before and between requests; abort on account change. No orders. Verify data licensing before collection and keep raw data local.
- Preserve the full returned structured NumPy arrays (including ties, flags and endpoint rows), SHA-256 per array, requested bounds, dependency versions, status and diagnostics. A manifest is written before acquisition and after each request. It is not tamper-proof; preserve copies and verify hashes before analysis.
- Engineering gate: each of four streams contains at least one valid in-window quote; no backward timestamps, timestamp-second mismatches, invalid bid/ask or out-of-range rows other than the closing boundary. Report quote gaps including edges and all missingness. Passing does not establish representative coverage or completeness. No price statistics or rankings in this pilot. Cross-check server UTC timing independently before qualifying data.
- Preflight command (safe now; no tick requests): `python -m goldedge.broker_ticks`. Capture command (only during the registered acquisition window): `python -m goldedge.broker_ticks --capture`. Keep MT5 connected; these are manually invoked, not scheduled tasks.
- The proposed 20-day session-stratified calibration study remains unregistered. Freeze its dates, session definitions, QA thresholds, costs, inference and stopping before inspecting its data. Verify commission, rollover/session terms and quote retention independently; actual execution latency/slippage cannot be inferred from this collector.
- Parallel next task: expand the 2015–2021 historical acquisition calendar under a separately registered protocol. Do not modify the original failed market screen or relax its thresholds retroactively.

API: https://www.mql5.com/en/docs/python_metatrader5/mt5copyticksrange_py
