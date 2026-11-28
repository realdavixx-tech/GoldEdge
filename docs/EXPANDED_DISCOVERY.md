# MARKET-003 | Expanded discovery qualification

Registered before new outcomes. This is a new descriptive acquisition/quality study; MARKET-001 remains inconclusive. No return-based date choice or retrospective threshold change.

## Calendar and gate
- Second Tuesday of February, May, August and November in 2015–2021, UTC one-hour windows starting 02, 08, 15, 19. Four instruments, 28 dates, 112 matched date-hours, 448 instrument-hours. Fixed UTC strata, not invariant local-session labels (DST matters). Pre-pandemic 2015–2019: 20 dates; pandemic/recovery 2020–2021: 8 dates. Labels are historical context, not inferred regimes.
- For each instrument-hour, retain MARKET-001 eligibility (54 fresh minute marks, 40 valid returns, 35 valid quote-proxy round trips, positive RMS). No forward fill, no price-based exclusion beyond those existing QA rules. For each regime/hour stratum, require 60% of planned dates passing all four instruments (12/20 or 5/8). Keep all missing and failed rows. No replacement dates. The gate is engineering/data qualification, not an alpha test. Later economic comparisons need exactly matched valid minutes and preregistered inference; this module does not rank markets or report cost outcomes.

## Source permission and offline acquisition interface
Dukascopy offers historical bid/ask exports and a documented BI5 interface (https://wiki.dukascopy.com/en/development/data-export/). Its general website terms restrict use and storage (https://www.dukascopy.com/swiss/english/legal-pages/terms-of-use/). Exact dataset-specific rights, automated access, private archival and intended FTMO-related use are unresolved. Do not scale automatic downloads or redistribute source data until permission is established. Review rights for existing data as well. Other providers must establish their own rights and instrument mapping. Source changes require a documented proxy comparison; do not silently pool feeds.

The new module makes no network requests. After authorization, stage one provider's canonical UTC hourly CSV exports under ignored local storage:
```
local/authorized-discovery/source.json
local/authorized-discovery/EURUSD/2015-02-10/02.csv
```
Each CSV requires timestamp_utc,bid,ask; preserve timestamp ties/order and explicit UTC offsets. Preserve original provider exports separately under applicable permissions, document conversion and symbol mapping. source.json requires nonempty provider, permission_reference, export_method, conversion_notes strings, authorized_for_intended_use=true, timezone="UTC", and symbols mapping all four canonical IDs to exact source names. A user declaration is not independent license verification. Never include credentials in metadata. Validated imported files are locally archived by SHA-256 per attempt; invalid files are not copied, but their hashes and error classes are recorded where available. Manifest checkpoints preserve missing and failed windows, not a tamper-proof ledger. No data after 2021 should be staged.

Safe calendar-only command:
```powershell
.\.venv\Scripts\python.exe -m goldedge.expanded
```
Only after source clearance and staging:
```powershell
.\.venv\Scripts\python.exe -m goldedge.expanded --qualify local/authorized-discovery
```
The second command writes a private manifest under local/expanded/. Register outcomes in the research journal before interpreting them. This module does not automate provider exports or yet append to SQLite; integration is a subsequent milestone.

## Regime-aware strategy research
Keep 2015–2021 discovery, four 2022–2023 outer folds and 2024–2026 sealed final test. The user raised a plausible post-COVID structural change; no evidence of an exploitable change has yet been measured.
Proposed training-window comparison: expanding since 2015, trailing three calendar years and trailing one calendar year, evaluated on identical chronological inner development folds (e.g. half-year tests during 2018–2021). Purge and embargo as in docs/RESEARCH.md. For any signal, freeze windows, inner selection rule and trial family before running; count every window × signal × instrument × parameter combination. Retain per-regime results, all no-trade days and dependence-aware uncertainty. A rolling-window candidate must earn promotion through development and then an untouched outer/lockbox evaluation. The existing expanding outer-fold recipe remains in force until a prospective amendment is registered before any outer outcome. Do not choose window lengths using 2022–2026 data. No strategy-specific protocol or performance results yet.
