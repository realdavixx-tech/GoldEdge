# GoldEdge 2.0

GoldEdge is an offline quantitative research project for discovering statistically defensible, economically viable systematic trading edges suitable for eventual FTMO evaluation. No profitable strategy or deployment is approved.

**Current phase: reset and reconciliation.** No new market runs or automation until the reset gate in [PROJECT_MASTER.md](PROJECT_MASTER.md) is satisfied.

## One workspace

Use the existing Windows checkout at `C:\GoldEdge` and the existing Python 3.13 `.venv`. Do not clone or extract releases into sibling directories.

| Location | Role |
|---|---|
| PROJECT_MASTER.md | Mandate, research workflow, active roadmap |
| PROJECT_STATUS.md | Verified current state and open limitations |
| AGENTS.md | Operating rules and safety |
| docs/NEXT_SESSION.md | Current next actions |
| docs/RESEARCH.md | Frozen research protocol |
| MASTER_KNOWLEDGE.md, RESEARCH_INDEX.md | Retrieval of literature and experimental evidence |
| goldedge/, tests/, fixtures/ | Existing implementation and synthetic regression tests |
| experiments/ | Frozen plans, historical tracked results and registry snapshot |
| local/ | Private data, central registry, results, checkpoints, books and recovery material |
| jforex/, scripts/ | Existing acquisition utilities pending dependency review |

## Registry and safe checks

The live registry for this installation is `C:\GoldEdge\local\registry.sqlite3`. The tracked `experiments/registry.sqlite3` is a historical snapshot, not an operational database. The live registry is private and ignored by Git. Some legacy runners explicitly choose separate databases; do not run them until routing has been reconciled.

Inspect the working copy from ordinary PowerShell:

~~~powershell
Set-Location C:\GoldEdge
git --no-pager status --short --branch
git --no-pager worktree list
.\.venv\Scripts\python.exe -B --version
~~~

For an authorized live research operation only, configure its session with `$env:GOLDEDGE_REGISTRY_DB = 'C:\GoldEdge\local\registry.sqlite3'`. Do not set it globally. Synthetic tests and smoke commands require an explicitly isolated disposable database. Do not run `setup.cmd` against the live registry; its historical smoke workflow is pending review. Use existing dependency pins in `requirements-historical-acquisition.txt` when needed.

## Research discipline

Preserve the frozen partition boundaries and all negative evidence. Use qualified discovery data first; construct candidates from falsifiable mechanisms, account for multiplicity and costs, and promote only on evidence. Do not access the sealed final evaluation or reserved data, submit orders or spend money without the relevant explicit approval.

Historical installation and reproduction instructions are available at [the pre-reset README](https://github.com/realdavixx-tech/GoldEdge/blob/fe06136092943d50398c48cf6e96aac956e2acc4/README.md). Historical commands are not current instructions.
