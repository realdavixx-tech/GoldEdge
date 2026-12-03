# BOOK-010 — complementary range-frequency screen

Date: 2026-12-03. Scope: frequency-only discovery, approved by operator; no P&L, actual fills, new acquisition, reserved access or Codex.

## Prior evidence

BOOK-010-FREQ-002 completed, operator-reported artifact `local/research/BOOK-010/frequency-b5522fcb-91a9-4383-bd75-caab3f30f7c1/frequency.json`, SHA256 `329a72bd69edd79bd1aff1bf0985a2dcd9830e85f5f978cbb553497a2c953e78`. PR #106 merged at d8fab4501b73a9b7e4b7e04d0f482333f0731c05. Counts: 1,065 DD, 209 FB, 795 SB, 2,069 raw labels; 1,398 five-minute clustered opportunities on 826 active days, 1,739 context-ready days and 1,827 weekdays. Ready-day rate 0.804; calendar-weekday rate 0.765; active share of ready days 47.5%. Annual ready-day rates 1.693, 0.789, 0.701, 0.930, 0.226, 0.761, 0.465. Minimum target not met; 341 additional clustered opportunities required on the same eligible support. Retain all three families unchanged, not validated or promoted. The exact prior daily ledger is local; operator-reported console output is not independent verification.

## New frozen family BOOK-010-FREQ-003

Four source-inspired signal definitions. Volman, *Forex Price Action Scalping* (2011), ch.10 (BB, e.g. p.127), ch.11 (RB, e.g. pp.147–149), ch.12 (IRB, pp.175–176), ch.13 (ARB, pp.211–223). The text distinguishes compressed boxes, tension at a range barrier, internal range bounces and pullbacks after breakout. Exact numerical rules below are systematic interpretations; they are not claims of faithful replication.

- BB: last six completed event bars form a 2–7 pip box, >=3 bars touch within one pip of candidate breakout side, median bar range no larger than preceding ten-bar median. Raw break by one pip before opposite edge is touched. Absolute box edges only; no adjusted line or discretionary broader context.
- RB: longest valid fixed trailing 60/30/15 minute window ending before final six bars, >=12 completed bars, >=12 pips width, >=2 separate contact episodes on both sides (one-pip tolerance, three-pip retreat). Final six bars inside known range. Five-bar squeeze: four near barrier within four pips, two touches within one pip, total width <=7 pips, >=3 nondecreasing directional low transitions. Break by one pip. No EMA gate or adjusted barriers in this simplified proxy.
- IRB: same compressed box, contained in prior outer range >=20 pips, near relevant outer quarter, >=10 pips room from trigger to opposite outer barrier; break inward. Mid-range IRB is not separately modeled because of overlap with BB.
- ARB: first raw break of known outer range, even without RB squeeze; five-pip outward excursion then later completed retest bar near barrier (two-pip tolerance). Require retest bar after excursion bar, width <=7 pips, later break of its extreme by one pip, expire after 30 bars. Invalidate if price travels more than two pips back inside barrier. New distinct boundary replaces previous active breakout in that direction; no ceiling-test or deep-reentry variant.
- All families use the same validated 70-event midpoint half-up grid, 60s raw gap reset, 100 completed bars, 90 minutes context, 08:30–09:25 London entry window, <=1 pip spread at actual crossing. Suppress same family/direction/barrier crossings within six completed bars, including pre-window or spread-rejected ones. No outcome-derived filters. Keep every weekday and the exact existing manifest; no changes to earlier DD/FB/SB. No threshold tuning.

Use frequency-only scope with fixed four-family trial budget. Verify prior report hash, day order and raw-event/readiness parity, then perform chronological union of seven labels using the prior fixed greedy five-minute spacing rule. Report the incremental count (not sum of individual family counts), newly active days, annual results and both ready-day and calendar-weekday denominator. Frequency is an opportunity proxy, not actual trades or evidence of profitability. Even a passing count does not authorize an outcome run. If target remains unmet, move to other source books or broaden session/instrument only with a new approved data scope; do not loosen these definitions repeatedly.

## Execution

After review, green CI and user-approved merge, synchronize clean main and ensure no competing registry writers. Run once:

```powershell
Set-Location C:\GoldEdge
git switch main
git pull --ff-only origin main
.\.venv\Scripts\python.exe -u -m goldedge.price_action_range_frequency --run
```

The --run flag authorizes the frozen frequency-only scope. The central registry receives a separate registered attempt; prior reports and plans remain untouched. Reuse the same manifest-restricted loader. Output local/research/BOOK-010/frequency-<attempt>/frequency.json; verify its SHA256 and preserve failed/unfinished attempts. CI is synthetic only. Actual runtime not measured.
