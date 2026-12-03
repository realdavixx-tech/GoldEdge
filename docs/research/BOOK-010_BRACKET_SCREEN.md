# BOOK-010 — fixed-bracket entry-quality screen

Date: 2026-12-03. New exploratory family BOOK-010-BRACKET-001. Operator approved testing all seven signal families after the frequency screens. No reserved data, new acquisition, broker, trading or Codex.

## Prior evidence

BOOK-010-FREQ-003 completed after PR #107 merged (025dee1afefe359d97f77be05c07cbc55ff60dee, successful CI run 47158031445). Operator-reported artifact `local/research/BOOK-010/frequency-62f901d3-fc0a-47d9-918e-a678556000bb/frequency.json`, SHA256 `ad98a73bbbdcc2104a795f6592524a62f2dd15760ce75f6ee6e8c45cbf419b00`. Exact daily artifact remains private; only console aggregate is available remotely. 21,391 raw labels: DD 1,065, FB 209, SB 795, BB 18,320, RB 336, IRB 534, ARB 132. Seven-family five-minute union 9,769 opportunities, 8,371 incremental over FREQ-002, 1,713 active days, 1,739 context-ready days, 1,827 weekdays. Ready-day rate 5.618, weekday rate 5.347, active share 98.50%. Annual ready-day rates 5.390, 5.699, 5.102, 6.202, 6.237, 6.502, 3.782. Frequency target met in all seven years; not actual fills. BB dominates 85.65% of raw labels and may repeatedly count overlapping rolling boxes. No exact author fidelity established. Preserve all earlier evidence; no signal retuning.

## Frozen design

First reproduce the complete seven-family daily ledgers from immutable 2015–2021 discovery input using the existing scanners and exact artifact hash. Verify identical daily serialized evidence, quote timestamp, direction, spread, decision window, duplicate family/direction/timestamp identity, and aggregate label counts. Record BB same-direction same-barrier repeats within five minutes; do not silently remove or optimize them. Abort before outcomes if parity fails. This audit confirms deterministic reproduction and quote identity, not independent author fidelity or correctness of every discretionary interpretation.

Then execute 21 separate arms: seven independent families x three prior cost scenarios. Fixed 1 standard lot, USD1/pipette. Long at ask plus adverse slippage, short at bid minus adverse slippage. Entry strictly later raw quote after 100/250/500 ms, 5,000 ms service window after eligibility; no same-event fill. Reference/conservative/stress market slippage 1/3/5 pipettes per fill. Emergency stop trigger at 10 pips from actual fill on executable side, delayed market exit after 50/100/250 ms; losses may exceed 10 pips. Target resting 10 pips from fill; require one-pipette trade-through, fill exactly at target. On a shared eligible quote target wins, then stop, then scheduled session liquidation. Scheduled market exit 09:30 London plus scenario entry/exit latency. $5 round-trip commission per lot, prior provisional scenario, not measured current account pricing. Historical bid/ask already includes source spread; no double counting. No news calendar, swaps, structural stops, sizing optimization or modeled venue queue. These are exploratory execution assumptions.

Every raw label is considered separately per family; no portfolio occupancy assumption. Same-family simultaneous opposing labels skipped; existing exit processed before a new decision on that quote. One pending entry or position per family. No arbitrary five-minute spacing in execution; instead report ignored-busy signals and actual closed trades. Raw gaps >60s censor pending entries/positions if exposure cannot be resolved; never fabricate closes. Keep all weekdays and known closed trades. Conditional complete days require causal context ready, exit quote within 5s after scheduled time, no censored exposure/pending entry or late session exit; report incomplete observations separately. Conditional observed drawdown uses quote-side liquidation marks with both fees and adverse exit slippage and stitches complete days; cannot establish FTMO breach probability. Same interval/quantity long and reverse market comparators are ex-post descriptive, not independently deployable strategies; target limit vs market asymmetry remains.

Decision: common complete-day support of all three costs, >=90% overall and >=70% each annual coverage; >=100 reference closed trades on >=50 active days; >=USD5 net expectancy per trade, PF >=1.3, positive absolute net and matched-long excess, >=4 positive years, positive conservative and stress net. Sample or coverage failure means insufficient evidence. Other failed checks mean no priority. Passing is interesting for follow-up only, not confirmation, deployment or automatically selecting maximum P&L. Report all results, yearly outcomes, trade/day and active days. Actual portfolio trade frequency requires separate shared-position replay after candidates are identified; do not add independent trade counts. Original confirmation protocol remains binding.

## Run

After synthetic CI, review and operator-approved merge, synchronize clean main with no other registry writers. Run once:

```powershell
Set-Location C:\GoldEdge
git switch main
git pull --ff-only origin main
.\.venv\Scripts\python.exe -u -m goldedge.price_action_bracket --run
```

The --run flag authorizes the frozen exploratory cost assumptions and exact scope. The registry records a unique attempt before audit, no silent rerun. Output private signal_audit.json, 1,827 daily JSON files and summary.json under local/research/BOOK-010/bracket-<attempt>. Preserve failures and partial files. No outcome work has been performed by engineering. Runtime unmeasured; the deterministic signal audit repeats scanner computation before execution.
