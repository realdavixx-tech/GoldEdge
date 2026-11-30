# HYP-004 research record — rejected discovery result

**Decision:** Rejected under the frozen HYP-004 discovery rule. This is a single XAUUSD discovery result for 2015–2021, not independent validation, broker calibration, FTMO suitability, or deployment approval. The original plan, signal, costs, risk, and inference gates were not changed. No reserved prices were accessed for this reconciliation.

## Outcome and decision gates

The linked recovery evaluated 299,464,400 ticks over all 1,827 registered NY weekdays. It recorded 1,642 breakout signals/trades, 158 no-signal weekdays, 21 empty ranges, three range-gap exclusions, and three stale-range exclusions. Base and stress reports each reconcile 1,642 breakout, long, and placebo trades; flat remained flat. Reported scenario issue lists are empty and the integrity gate passed.

| Frozen gate | Result | Evidence |
|---|---|---|
| Source, plan, coverage, denominator, and code integrity | Pass | Report `integrity=true`; all 1,827 weekdays and 299,464,400 ticks reconciled; no scenario issues |
| Minimum sample | Pass | 1,642 closed trades per active arm/scenario; base breakout had 802 longs and 840 shorts |
| Paired breakout-minus-long screen | Fail | Five-day blocks: mean −$0.981171/day, one-sided p=0.984201, lower 95% bound −$3.651834/day; frozen hurdle +$2.50/day |
| Best-day/year sensitivity | Fail | Five-day mean after removing best paired day −$1.329463/day; after removing best paired year −$1.369923/day |
| Positive base net | Fail | Breakout net −$6,893.80; mean −$3.773290/day |
| Positive stress net | Fail | Breakout net −$14,831.30; mean −$8.117843/day |
| Path risk | Fail | Maximum observed drawdown $7,296.90 base and $15,168.80 stress, both above the $5,000 limit. Worst opening-to-low daily declines were $441.30 and $450.00, below the $1,000 daily limit; the combined gate still fails on drawdown. |

The five-day paired p-value and confidence bound fail the frozen economic test. Sensitivity results at block lengths 2, 10, and 20 days are respectively p=0.984951/0.988151/0.988101 and lower bounds −$3.615599/−$3.559223/−$3.534866 per day. These do not change the primary decision.

| Arm | Base net | Stress net |
|---|---:|---:|
| Breakout | −$6,893.80 | −$14,831.30 |
| Matched long | −$5,101.20 | −$12,881.20 |
| Placebo | −$5,641.30 | −$13,451.50 |
| Flat | $0.00 | $0.00 |

The active arms' negative absolute net and failed paired screen do not support an edge. Observed equity is not a continuous risk bound; the experiment used fixed size, hypothetical costs, and no protective stop. No candidate advances.

## Recovery provenance

The frozen plan is `experiments/hyp-004.json`; the recovered attempt did not change it. The original attempt `770f2e52-1c2d-4cce-8a1e-7c9ffce9d806` ended with a recorded operator-reported access violation in `python313.dll` (`0xc0000005`, exit −1073741819), at 1,700/2,557 calendar days with last decision date 2019-10-21. Root cause remains unconfirmed and that attempt has no strategy conclusion. Its registry status is `error`; its partial files and incident record remain preserved.

The incident record is `local/hyp-004/results/770f2e52-1c2d-4cce-8a1e-7c9ffce9d806.incident.json`, SHA-256 `acacc794ee376df0b3ce7fdc50c77822353e191274d11d0d1331fae186b4ad05`. Recorded partial artifact hashes are:

| Original partial artifact | SHA-256 |
|---|---|
| `base_active_marks.csv.gz` | `4cd61ba9cb6f4778ccac947a72b85f84e9a131bc9074ac4db85eadc18ee6c717` |
| `decisions.jsonl` | `12e4a5340df5e8186ec9ac03eb5cbb6b9865d9561e5f61e9568500fbac445d9c` |
| `stress_active_marks.csv.gz` | `86cb6b785290082eddc95e8d6dfdf1007cfcf230d5ba4349bcf87f7a7165344d` |

Recovery attempt `3944eee1-459f-4fb9-a9cb-75a94e7172f0` started 2026-11-29 18:09:40 UTC and finished 18:27:25 UTC. The registry result is `rejected`; its report SHA matches the local report and registry evidence. The report SHA-256 is `8e4ce46c35c37f79008dc5ae7339d01ff66d88811ef5b8bb0541d7049b366988`. All seven report artifact hashes were recomputed from local files and matched:

| Recovery artifact | SHA-256 |
|---|---|
| `base_active_marks.csv.gz` | `342dbb6821b0c6461aacccb0c22705148d371ebd224feb0660f9a5a8c0218e39` |
| `base_daily.json` | `d1efc333040809b605d33a1aae614c71f483719281dfe65e2abab44a0d83b8ac` |
| `base_trades.json` | `e512a281e456d55b21e6d3a46158e13d8053832c7047761de852c9246f1fb0a2` |
| `decisions.jsonl` | `b5ca38f27a4c8a389785120ca3710662a6b5fba6c8922daa9bf8b68fc50e5f58` |
| `stress_active_marks.csv.gz` | `32db3cbed4a58e09f0d77e03feee951d21abd50bb663f084735ed79b367df6a8` |
| `stress_daily.json` | `d203a595b35b10b4d68f5a6c4942ef75e6d6b9c3abe803a42259a8731f954061` |
| `stress_trades.json` | `409b5c434523fb986f23ab1fe97cfe98a662ae69135b713e3063386972236e70` |

Recovery identity binds the result to: original attempt `770f2e52-1c2d-4cce-8a1e-7c9ffce9d806`; plan SHA-256 `9a105b6e6212b42d5ab0ba310732f76724f2a9c00d3ab97ae0aece626ceddfcd`; recovery code SHA-256 `64e99b4584fb5197f23c150d3fcebdad5184e66d8fa6ff4855d863cbb26e8414`; discovery manifest SHA-256 `0203fd9cc189f90a53c4dbeafd9565dbf8d77f344ee51576ede75a1ab8819efa`; ORB coverage report SHA-256 `c3562392d2dbd1cee89ac6aed36fbf8f973681183147ffd1c898a8c52de1ee1f`; ORB coverage days SHA-256 `b885aabba366a296d3142458d5c6d7ab230608ce9d935b62548e25a9fe29fcc2`; source attempt `44abfe93-04b1-45c2-988c-42307e33be72`; and PERF-QUAL-003 attempt `ecdd00a5-8a77-448c-8408-2f2d54f96358`, report SHA-256 `2f4fd8d7eac96fffacc52092d7bf585b8d48ac184344510322ff8af9918bd1fc`. Recovery used seven-day checkpoint chunks on Windows 11, CPython 3.13.17 x64, and Polars 2.2.0.

## Evidence locations and handling

- Frozen plan: `experiments/hyp-004.json`
- Original incident and partials: `local/hyp-004/results/770f2e52-1c2d-4cce-8a1e-7c9ffce9d806.incident.json` and sibling attempt artifacts
- Recovered result: `local/hyp-004/results/3944eee1-459f-4fb9-a9cb-75a94e7172f0/report.json`
- Authoritative attempt history: `experiments/registry.sqlite3`
- Frozen recovery implementation: `goldedge/hyp004_recovery.py`

The recovery is complete. Do not rerun, resume, retune, or use its discovery outcome to open reserved data. Preserve the original incident and all artifacts. Any future independent idea requires a separately motivated and registered design. HYP-004 does not validate a strategy, broker costs, FTMO suitability, or deployment.
