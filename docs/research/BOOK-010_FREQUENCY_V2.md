# BOOK-010 — frequency screen after the first historical experiment

Date: 2026-12-03.

## Preserved empirical evidence

BOOK-010-EURUSD-EXP-001, attempt 09559778-0f3f-4544-b0e0-c729f481af71, merged release 35c69bb88b1aa21d7ded89c42e57d6cb51f16e9e, plan SHA256 36d6b85f1afd486f5255468733dfa0d81703910b27813c8d0272c4484a521f6b. Operator-reported completion and verified summary SHA256 d4295db75e4357bf222d33e93f6ee46fd31f6201c791a52d276e29aeed261326; 1,827 daily evidence hashes verified by operator. Private output remains local. Full 14-arm summary has not been supplied for independent interpretation.

Primary DD: 1 trade on 1 active day, +USD95, matched-long excess -USD1, one positive year. Conservative/stress net +USD95. Primary FB: zero trades. Both insufficient_evidence, neither promoted. Common observed-complete support 1,726/1,827 (94.47%); 2021 199/261. DD primary 13 gate evaluations, 7 both passed, 6 defended obstacles; price-change DD 5 evaluations, all both passed, no signal. FB primary 153 gate evaluations, 111 both passed, 153 forceful-impulse rejections, 129 substantial-pullback, 88 EMA, 41 path, 1 stop-fit. Price-change FB 164 evaluations, 119 both passed, 164 forceful-impulse, 146 pullback, 102 EMA. Reasons overlap; evaluation counts are not unique trades. Do not rerun or overwrite V1. This supports a low-frequency implementation finding, not a conclusion about author strategy profitability.

## New user-approved research objective

Aim for at least one actual valid portfolio trade per trading day on average, ideally 1–3, without forcing a trade. A portfolio frequency target is not a requirement that every component trades each day. Measure both average and fraction of days with an opportunity. Low-frequency components may have a portfolio role but are not the first engineering priority. Test signal availability before investing in complete execution logic. No override to the frozen confirmation protocol or FTMO risk constraints. Profit factor 1.3 and positive conservative-cost expectancy are prospective later screening targets, not evaluated here.

## BOOK-010-FREQ-002

New registered descriptive family, three fixed source-inspired proxies DD/FB/SB. No P&L, fills, exits, optimization or reserve access. Same verified EURUSD discovery inventory, all-update 70-event midpoint half-up grid, 60s gaps reset, 100 completed bars and 90 minutes of history, entry clock 08:30–09:25 London. All 1,827 weekdays retained, 11 missing not silently excluded from calendar denominator. Coverage based on causal availability, not later exit quotes.

Source rationale: Volman, Forex Price Action Scalping, 2011, printed pages 39–43 (DD groups near EMA after trend pullback, break of group extreme), 61–69 (FB after strong abrupt surge and first break of pullback, EMA a visual aid), 79–85 (SB after an initial break and renewed countertrend attempt). These are discretionary concepts, not exact numerical algorithms. V2 uses a two-left/two-right strictly confirmed swing anchor and variable-length favorable move up to 60 bars old, minimum 12 pips; active swing survives newly confirmed pullback pivots. A subsequent completed pullback is required. The 30–70% depth band is a broader systematic interpretation, not a literal author rule; report the 40–60% core count separately. DD two compressed small bars near rising/falling 20EMA, two-pip dispersion. FB first observed break only, impulse efficiency >=0.60 and median range expansion OR increased bar speed by factor 1.5, max seven-pip signal bar; no mandatory EMA proximity for FB. SB first break followed by completed retest within two pips and twelve bars, near directional EMA, then a later break. These are predeclared SIs, not an exact reproduction; first observed break after known swing/pullback can miss earlier intrabar attempts. Bar-closed geometry and subsequent raw quote crossing avoid using future bars to confirm a trade. Spread gate <=1 pip at crossing, no assumed execution. Each family counted once per active swing, regardless of earlier rejected crossing. No new parameter search.

Raw labels are not actual trades and may overlap across families or directions. Greedy shared five-minute separation reports clustered portfolio opportunities (not a position occupancy constraint or actual fills). Report unclustered labels, active-day coverage, annual frequency, core depth counts, armed evaluations and spread rejections. Compare >=1 clustered opportunity per context-ready day and per all calendar weekdays; also report actual active-day share. Inadequate frequency deprioritizes these proxies. Even a passing count is only grounds for a separate, approved net-cost execution study, not profitability. No additional five-minute threshold search or repeated loosening to meet target.

## Run after review and approved integration

```powershell
Set-Location C:\GoldEdge
git switch main
git pull --ff-only origin main
.\.venv\Scripts\python.exe -u -m goldedge.price_action_frequency --run
```

The --run flag authorizes this exact frequency-only scope. Existing clean main and central registry required, no active writers; exact V1 summary fingerprint checked, old evidence unchanged, one unique attempt registered before reading the manifest. Results retained in local/research/BOOK-010/frequency-<attempt>/frequency.json. A failure is preserved and must not be silently rerun. Synthetic tests only in CI. Runtime not yet measured. No Codex.
