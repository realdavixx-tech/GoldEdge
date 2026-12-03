# GoldEdge session handoff — 30 November 2026
Historical handoff only — superseded by GoldEdge 2.0. Follow the [current roadmap](../../PROJECT_MASTER.md) and [current handoff](../NEXT_SESSION.md), not the old tasks below. Read the final integration checkpoint below before following older PC tasks. No emails required for development. No new market price access, live orders, paid challenge, strategy rerun, registry modification or lockbox opening this session.
 
## Delivered on PR72
- COST_001.md: dated FTMO policies, frozen cost assumption audit, prospective protocol proposal. No registration/calibration.
- FTMO_EXECUTION_REFERENCE.md: account/contract and execution reference, terminal verification checklist; support draft optional, not sent.
- TRANSACTION_COST_MODEL.md: pure accounting and explicit evidence modes.
- MT5_COLLECTION_ARCHITECTURE.md: guarded read-only collection design; existing Jan4 pilot unchanged.
- PERFORMANCE_ENGINE_V4.md: generic reference/ledger/recovery/qualification design.
- goldedge/v4_cost.py and tests/test_v4_cost.py: isolated scenario-only Decimal arithmetic, 12 synthetic test methods. GitHub GoldEdge tests workflow 46339339638 success at head 5e822f42496aba68859b7e08ebd2bf3e9136fda5; subsequent documentation commits require final-head CI check. Local full-suite count unverified (250 expected if main base remains 238).
- COST_001_MARKET_ECONOMICS.md: retrieved Phase0 and paired results, fee-only illustrative overlay, Dukascopy/FTMO proxy limitations, prospective comparison proposal. No statistically validated ranking. Prioritize US100 and EURUSD data-readiness in parallel while retaining XAUUSD engineering baseline; US500 remains eligible. 
- HYP_004_RESEARCH_RECORD.md: original interrupted attempt and recovery lead; final local evidence unavailable, no verified rejection.
 
## Earlier PC priorities before recovery verification (historical)
1. High reasoning: reconcile HYP-004 local process and report, actual hashes, full report, registry, parent incident, checkpoint tail and final artifacts. If complete, record final result and gates before any merge. If active leave repository/environment alone; if report exists do not rerun. Unverified prior conversation numbers are not evidence.
2. Review PR72 final-head Windows/Linux CI, conflicts and scope; only after recovery safely stopped and reconciled, merge if approved then pull/test existing suite, verify actual count. Do not change prior frozen plans. Do not merge during active run. 
3. Medium: existing MT5 metadata-only snapshot on appropriate demo profile, trading/API disabled; command python -m goldedge.broker_snapshot, no tick requests, preserve local JSON/hash. Inspect platform-visible commission/band and session specifications without recording reserved market price series. If this cannot be done without price inspection, defer. No email dependency; unknown facts stay unknown. Do not turn on trading. No Jan pilot capture before authorized window.
4. High: inspect previously acquired MARKET-003 QA manifests and availability, especially US100 and EURUSD; no new outcome screening. Decide fixed separate discovery-only intended-use diagnostic and acquisition scope based on data rights and coverage. Preserve failed gates; no threshold tuning. Gold archive intact. No full multi-market history acquisition until protocol frozen. 
5. Medium: V4 Stage B ledger/lifecycle in isolated branch after stage A verification, synthetic fixtures only; then generic reference replay and crash recovery. No market-data use or performance claim until qualification. 
6. High: freeze prospective COST-001 calibration schedule and criteria before acquisition. BROKER-PILOT-001 Jan4 15–16 UTC; follow original capture guard Jan4 16:05–Jan6 16:00 UTC. Broader proposed Jan11–Feb5 not registered; complete exact terms, data rights, window/session/calendar, QA/inference before collection. Demo execution study separately authorized. No 2024–2026 price reads.
 
## Decisions and cautions
Public provider policies are dated, not current observed exact conditions. FTMO advertises zero index commissions, but actual per-symbol profile and volume bands require verification. Published policy + synthetic scenario permits engineering; does not demonstrate broker calibration. No emails mandatory. Keep 2015–2021 discovery, 2022–2023 walk-forward, 2024–2026 final sealed, 2027+ prospective/reserve as separately frozen; no partition changes. Do not restart encyclopedia, Astra independent mandate continues. No strategy established as profitable or approved. Resume with this handoff, not conversation length.

## HYP-004 local evidence reconciliation — 30 November 2026
The local recovery is complete and verified read-only. The linked attempt `3944eee1-459f-4fb9-a9cb-75a94e7172f0` is recorded `rejected`, report SHA-256 `8e4ce46c35c37f79008dc5ae7339d01ff66d88811ef5b8bb0541d7049b366988`; all seven report artifacts match their recorded hashes. The original native-interruption attempt remains preserved with unconfirmed root cause. See [HYP-004 research record](HYP_004_RESEARCH_RECORD.md) for paired inference, all gates and full provenance. This supersedes the earlier handoff statement that the result was unavailable.

Recovery was reconciled before integration. PR #72 has since merged into main. Do not merge without explicit approval. Do not rerun HYP-004 or alter its frozen plan. Reserved data and live orders remain out of scope.

## Final integration checkpoint — 30 November 2026

PR #72 reconciles main’s encyclopedia and COST-001 foundations with the verified HYP-004 rejection, permanent agent instructions and V4 transaction-cost architecture. The two COST-001 drafts remain proposals. Review and freeze one prospectively after resolving the scope, schedule and coverage differences and confirming collection rights. Keep HYP-004 closed and preserve the original incident.

PR #72 carried the research reconciliation, followed by PR #73 with the Controller V1 qualification and automation handoff. No Controller V2 work, reserved or historical data access, frozen plan changes or orders were authorized during integration preparation.

### Controller V1 and sequential review

The operator's Windows PowerShell qualification passed for deterministic execution, repeat-skip behavior and one read-only AI invocation. The [V1 qualification record](https://github.com/realdavixx-tech/GoldEdge/blob/fe06136092943d50398c48cf6e96aac956e2acc4/docs/GOLDEDGE_AUTOMATION_V1.md) preserves the exact usage, elapsed time and final hash. Actual model and reasoning effort remain unverified from JSONL.

Prepared PR #72 against the fetched main at `b1059ea` and stacked PR #73 on PR #72’s resolution `6315ccf`. Windows local regressions passed with 250 tests on #72 and 266 on the stack. Windows and Ubuntu checks passed on the reviewed heads. Main includes #72 at `8347681`, #73 at `2b42e5b` and #74 at `a97f9c0`.

For the next session, use the integrated main baseline. Keep COST-001 prospective and resolve data rights and draft coverage differences before protocol freeze. Leave the verified HYP-004 rejection and original incident closed to rerun. Prioritize V2 isolation and qualification design, remote management review and usage monitoring only in a separately assigned session. See the [automation roadmap](https://github.com/realdavixx-tech/GoldEdge/blob/fe06136092943d50398c48cf6e96aac956e2acc4/docs/NEXT_SESSION.md#goldedge-automation-roadmap--next-session).

## 1 December follow-up

[Controller V2.1](https://github.com/realdavixx-tech/GoldEdge/blob/fe06136092943d50398c48cf6e96aac956e2acc4/docs/GOLDEDGE_AUTOMATION_V21.md) adds offline synthetic qualification, exact path checks and simulated approvals. OS isolation qualification and live write execution remain pending.
