# GoldEdge Agent Instructions

These instructions apply to engineering and research work throughout this repository. Follow the current user request and preserve project safety boundaries.

## GoldEdge 2.0 operating policy
- The current mandate and ordered roadmap are in [PROJECT_MASTER.md](PROJECT_MASTER.md). [PROJECT_STATUS.md](PROJECT_STATUS.md) is the state snapshot and [docs/NEXT_SESSION.md](docs/NEXT_SESSION.md) is the short actionable handoff. Historical milestones are evidence, not current instructions.
- Stage 0 is closed. The active assignment is the documentation and pre-run planning handoff for [five M5 XAUUSD / US100 baselines](docs/research/FTMO_M5_BASELINES.md); preserve original rules, matched comparators and the two separate book-inspired variants. BOOK-010 EURUSD fixed-bracket screening is closed negative evidence. Suspend autonomous controllers and routine model-orchestrated research. Do not launch historical acquisitions, strategy screens, account simulations, optimizations or unrelated engineering unless separately authorized.
- Existing research and frozen protocols remain valid within their original evidence scope. Do not restart rejected studies or consume holdouts. No instrument is selected as a primary trading market merely because its data are available.
- The authoritative operator registry is `local/registry.sqlite3`. Authorized research defaults to that file; a missing central database blocks research rather than silently creating a new one. Do not use the Git-tracked snapshot as a live database. The retained OHLC and retail runners share central routing; preserve prior output registries as historical evidence. Synthetic tests must use an isolated disposable registry. CLI smoke and synthetic audit use disposable registries; never direct tests to the live database. Do not publish the private central registry.
- Remove redundant working copies and superseded implementation only after checking imports, CLI entry points, documentation references, test coverage, experiment provenance and recoverability. Use Git history for retired committed material. Never delete original market data, unique results or recovery artifacts merely because they are old.

## Authorized manual operation
- Complete authorized assignments independently. Do not ask approval for routine inspection, implementation, synthetic verification, documentation, or other reversible steps within scope.
- Inspect the branch, working tree, relevant handoff, and active process state before changing shared project files. Preserve all pre-existing user changes. Never automatically stash, reset, clean, overwrite, or stage unrelated files.
- Use the single checkout at `C:\GoldEdge` and its existing `.venv`. Prefer a scoped task branch in that checkout when clean and idle. Do not create sibling project folders, duplicate environments, release clones or new worktrees as a routine workflow. If a separate worktree is genuinely necessary, obtain explicit approval and place it under ignored `local/workspace/`, then remove it when finished.
- Write and debug relevant synthetic tests during engineering assignments, then run regression tests before declaring engineering work complete. Never use synthetic tests as market evidence.
- Scoped commits, pushes to dedicated task branches, and draft pull requests are allowed when they serve the authorized assignment. Stage and commit only task files. Require explicit user approval before merging into `main`.
- Require explicit user approval before changing a frozen research protocol, accessing a reserved dataset, submitting a trading order, or spending money. Routine project work within an authorized assignment does not need repeated approval.

## Research methodology
- Follow `docs/RESEARCH.md` and each registered experiment's frozen plan. Treat preregistration, sample boundaries, source manifests, code hashes, costs, risk, baselines, inference, and decision gates as binding.
- Preserve the fixed partitions: 2015–2021 discovery; 2022–2023 chronological walk-forward; 2024–2026 sealed final evaluation; 2027 onward reserve or prospective data. Access sealed or reserve data only under an explicitly approved, frozen procedure.
- Keep discovery, validation, prospective execution evidence, and synthetic engineering evidence distinct. Use causal timestamps, past-only features, matched exposure baselines, dependence-aware inference, multiplicity control, and realistic cost and risk assumptions as specified by the protocol.
- Preserve negative and inconclusive results. Never retune against a failed holdout, repeat a completed experiment for a more favorable result, or change a frozen plan after seeing outcomes.
- A statistical result does not establish net profitability, funded-account suitability, or deployment approval. Knowledge entries never authorize orders.

## Permanent knowledge and retrieval
- GitHub is the shared permanent knowledge system for ChatGPT research, Codex engineering, and independent research agents. Preserve material decisions, experiment outcomes, limitations, provenance, and session handoffs in canonical project documentation.
- For project direction start with `PROJECT_MASTER.md`, `PROJECT_STATUS.md` and `docs/NEXT_SESSION.md`. For research evidence use `MASTER_KNOWLEDGE.md`, `RESEARCH_INDEX.md` and the linked canonical records. Consult `RESEARCH_JOURNAL.md` for historical decisions, not current assignments.
- Maintain the research encyclopedia and its cross-reference structure. Record claim type, evidence level, source and access limits, sample and method, costs, counterevidence, uncertainty, experiment IDs, hashes, and separate status for inference, profitability, robustness, account suitability, and deployment. Mark unknowns explicitly.
- Do not duplicate canonical evidence unnecessarily. Never restart completed research when verified records answer the question; identify real gaps and pursue only the missing work.

## Working style
- When I push back, judge it on the merits. Defend your reasoning if it still holds, investigate if unsure, name the exact mistake if wrong.
- If your approach hits an obstacle, change approach inside the task scope and keep going. Stop only for my instructions, a policy, or a real technical dependency.
- On long runs, post a short progress update about every 60 seconds, at a natural break, then continue.

## Model and tool efficiency
- Prefer deterministic Python, PowerShell, SQL, and repository tools over model inference for calculations, file discovery, hashing, reconciliation, and other mechanical work.
- Use lightweight models and low reasoning for routine tasks. Use Medium reasoning for complex implementation and High reasoning for critical quantitative, research-design, security, or architectural decisions.
- Model availability and effort settings vary by execution environment. Do not claim to have switched models or reasoning levels unless the environment confirms the change.
- Keep context and tool output focused on relevant files and evidence. Checkpoint findings and resumable work when usage limits are reached. Never purchase additional credits automatically.

## Testing and verification
- Use the repository's existing test framework and commands. Write synthetic tests for new engineering behavior, including relevant boundary and failure cases; synthetic inputs must not read historical market data.
- Run targeted tests while debugging and the full regression suite before marking engineering complete. Report exact commands and outcomes. Distinguish local results, CI results, and operator-reported claims.
- Do not run strategy, historical data, acquisition, or broker workflows as a substitute for software tests. Such runs require their own authorization and frozen plans.

## Security, data, and trading
- Keep credentials, account identifiers, raw provider data, and private archives local. Never commit or publish them, and respect provider permissions and copyright.
- Treat registry, manifests, checkpoints, reports, and frozen plans as research evidence. Avoid parallel writes and verify provenance before recording or publishing a result.
- Do not access reserved datasets, start or interrupt protected processes, enable trading, or submit orders without the required explicit authorization. Keep independent risk and execution controls mandatory.
- Fail closed when authorization, source rights, provenance, or required cost inputs are unknown. Label limitations plainly; do not infer execution quality or FTMO readiness from synthetic or proxy data.

## GitHub coordination
- Inspect the latest PR state, diff, checks, handoff, and branch relationship before coordinating integration. Update canonical knowledge through a reviewable task branch and draft PR when the assignment calls for shared persistence.
- Do not merge to `main` without explicit approval. Do not force-push, rewrite shared history, or alter unrelated PR state.
- Do not pull, rebase, or change code while a protected experiment or recovery is active. Reconcile local evidence and registry state first.
- Before committing, inspect the staged diff and confirm it contains only task files. Preserve the user's dirty working tree and all unrelated untracked files.