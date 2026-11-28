# GoldEdge | Phase 1

**Goal.** Determine whether a repeatable, independently discovered XAU/USD effect survives executable prices, uncertainty and FTMO drawdown limits. This release provides the research bench. All sample prices and sample P&L paths were invented.

## Start on Windows

1. Extract the complete ZIP into a writable project folder. Open the extracted **GoldEdge** folder containing **setup.cmd**. In Explorer's address bar type **powershell** and press Enter.
2. Run the command below. If the Python launcher or 3.13 is missing, install the official 64-bit CPython 3.13 runtime and launcher. If the new Python install manager is already installed, use **py install 3.13**. Return to the folder and rerun setup. [Python for Windows](https://www.python.org/downloads/windows/) · [Windows documentation](https://docs.python.org/3.13/using/windows.html)

~~~powershell
.\setup.cmd
~~~

3. Expect 13 tests passing, a JSON result labelled **synthetic_only**, and **GoldEdge Phase 1 ready.** Running setup again appends a separate reproducibility run. The counts describe invented scenarios. They do not estimate gold returns or challenge odds.

**Environment.** CPython 3.13 x64, CPU only, an isolated virtual environment and zero package downloads after Python installation. The Ubuntu/Debian equivalent from this folder is below. The exact interpreter build is recorded on every attempt, useful if results ever differ across machines.

~~~sh
python3.13 -m venv --without-pip .venv
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m goldedge smoke
~~~

## Project map

| Location | Purpose |
|---|---|
| docs/RESEARCH.md | Precommitted partitions, hypothesis design, inference, promotion and retirement |
| docs/DATA_AND_EXECUTION.md | First real-data task, quote contract, FTMO profile and calibration |
| PROJECT_MASTER.md and RESEARCH_JOURNAL.md | Decisions, verified results, limitations and next milestone |
| experiments/registry.sqlite3 | Portable project history. Includes plans, technical failures and results |
| experiments/*.json | Engineering and pilot registrations plus a template for a new hypothesis |
| goldedge/ | CSV audit, execution arithmetic, chronological splits, risk simulation, journal and CLI |
| fixtures/ and tests/ | Synthetic inputs and regression checks |
| local/raw/ | Content-addressed private originals, created on import |
| MANIFEST.sha256 | Checksums of shipped files at release, before you add local runs |

## Everyday commands

Run these from the project root in PowerShell. Activation is optional.

~~~powershell
.\.venv\Scripts\python.exe -m goldedge history
.\.venv\Scripts\python.exe -m goldedge folds
.\.venv\Scripts\python.exe -m goldedge audit fixtures\synthetic.csv --source synthetic
~~~

The second fixture, **fixtures/crossed.csv**, deliberately fails an audit and records an error. Tests use temporary journals. The smoke run and the audit commands write to the project journal.

**Preserving work.** Keep this working directory and back it up after each research session with the CLI closed. Keep the database and any private data together. Unzip newer releases into a separate directory before migrating code so your journal and inputs survive. For project handoff, include a private backup of the registry, code, configs and research notes. Share feed files only within provider permissions. Source fingerprints identify revisions. Keep the corresponding code for every experiment you intend to reproduce.

## Record an experiment

Copy **experiments/strategy-template.json** to a new file, assign a unique ID and fill every field before evaluating the hypothesis. Write a small metadata JSON object with dataset checksums, code revision, config hash, number of variants and RNG seed. Register, start, then close the attempt with an evidence JSON object holding metrics, uncertainties, file hashes and the decision rationale. These examples assume your own paths and ID.

~~~powershell
.\.venv\Scripts\python.exe -m goldedge register experiments\H001.json
.\.venv\Scripts\python.exe -m goldedge start H001 experiments\H001-inputs.json
# Substitute the UUID printed above.
.\.venv\Scripts\python.exe -m goldedge finish YOUR-UUID rejected experiments\H001-result.json
~~~

Use **inconclusive** for insufficient evidence and **error** for a technical failure. A crash leaves an unfinished attempt. Close it with the cause and start a new attempt for a retry. Changed designs receive a new ID with the previous ID as parent. The CLI preserves prior results. The local database is editable by its owner, so keep timestamped backups for independent review.
