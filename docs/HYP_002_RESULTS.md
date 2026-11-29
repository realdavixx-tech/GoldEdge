# HYP-002 discovery result | 2026-11-29
Status rejected; no provisional candidate. Operator supplied complete console JSON; local files/registry not independently inspected remotely. 155 regression tests passed locally before run (0.852s). Frozen plan unchanged. 
- Attempt aec7fa96-6b46-416b-9a78-49fa6faddb0a; source DATA-CONT-002 44abfe93-04b1-45c2-988c-42307e33be72; coverage c24a1976-774d-4930-ad6f-fb750ee0e024.
- 299464400 ticks, 1827 NY weekdays, 5481 slots: 3388 signal, 1990 no signal, 63 no prior endpoint, 40 stale. All 3388 closed per active arm in each scenario; no reported issues, expiries or unresolved exposure. Runtime 1768.5404295s. No local reserved prices accessed.
- Fixed 10oz, starting USD100000 per independent arm. Hypothetical cost/latency, no protective stop. See experiments/hyp-002.json for exact plan.

| Arm | Base midpoint gross USD | Base net USD | Stress net USD | Base observed max DD USD | Stress observed max DD USD |
|---|---:|---:|---:|---:|---:|
| Reversal | 439.095 | -15968.80 | -31976.90 | 16101.30 | 32017.10 |
| Continuation | -439.095 | -16850.40 | -32765.60 | 17291.90 | 32912.90 |
| Matched long | -1893.605 | -18304.90 | -34270.00 | 18512.10 | 34462.70 |
| Placebo | 1968.095 | -14443.10 | -30460.50 | 14779.00 | 30653.20 |
| Flat | 0 | 0 | 0 | 0 | 0 |

Reversal base midpoint gross per trade $0.129603, execution cost $14036.295 aggregate plus $2371.60 commissions = $4.842944/trade total modeled friction, net -$4.713341/trade. Stress midpoint gross $394.40 aggregate, execution cost $27628.10 plus commissions $4743.20. Continuation base net -$4.973554/trade. All seven years and all three decision hours negative for both candidates under both scenarios. Placebo less negative than both candidates, not selectable. No cost-free statistical significance established, and lower costs alone do not establish a viable edge. These results are conditional on fixed sampling and hypothetical execution; do not generalize to all gold or all mean reversion.

## Frozen decision gates
20,000 bootstrap replicates, seed 4317, $2.50/day hurdle, paired candidate minus matched long; primary 5-day blocks. Reversal uplift $1.278654/day, unadjusted p=.8160092, Holm p=1, simultaneous lower bound -$1.407718/day. Continuation uplift $.796114, p=.8918054, Holm p=1, lower -$1.908374. Neither rejects. Sensitivity lengths 2/10/20 all lower bounds negative and p>.80 for both. Removing best paired day leaves +.925630/+ .430285 daily uplift; removing best paired year (2020 reversal, 2021 continuation) leaves -.060958/-.295658. Sample gate passes both; paired, positive base, positive stress and combined risk gates fail both. Daily observed decline below $1000 in both scenarios (reversal $477.10/$490.40, continuation $398.50/$411.10); cumulative observed drawdown exceeds $5000 in both. No FTMO lifecycle tested. Reject advancement, no retuning or repeated HYP-002 P&L selection, no walk-forward/lockbox opening.

## Evidence hashes (operator reported, independent local verification pending)
Path local/hyp-002/results/aec7fa96-6b46-416b-9a78-49fa6faddb0a/report.json
- report 252f4c126a3e60d3ce56cf4aab7e5cea99bbe62690a3840c36804578895557fb
- plan a88c1c74bc352647da393cc691f49d29f01c1e6f7be257f897959453cdeb3977
- code ef5854d30b3efc142b79bc5adaca157611d32518cd74f67b92af265223cbe8f8
- base_active_marks.csv.gz 52dddcf28051c0b606d6a6945219ca1dad4bc69dd0b35e9076033ec65a8eb3f2
- base_daily.json 867c38adcb3e51bce42be507788c68e32b080ba29311c41450b13ac86b16c234
- base_trades.json 8e34b786cbfd3bb35ba2c96ca8c4b03447fd35a1146228d9ea0998cd39f2ab14
- decisions.jsonl acdbf1f831463915fbc8140083b5a9cd67799d8b9b70aebd7c772cf8cb735a78
- stress_active_marks.csv.gz d1919bd59c5c85bb7ad73cfc74d3162c4ce1bd2deaf7af2d9d91c5b9a57f5538
- stress_daily.json d3cb9c325f56fc8028a13c98dc688bfac95d0c599f6abd683fb175c5cabc453d
- stress_trades.json 2e5103aaada610bdf0fc0443b5f42999e2ad0dc0c2610aad30e146046ecf7022

Next: verify saved report and listed hashes/registry before pulling PR49; preserve frozen result. Synthetic performance benchmarks and independent new mechanism literature review, not optimize HYP-002 parameters. Longer horizons and different mechanisms/instruments are open hypotheses, not demonstrated improvements. No funding or real orders.
