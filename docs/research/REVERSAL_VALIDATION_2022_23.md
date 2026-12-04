# REVERSAL-VALIDATION-2022-23

Separate from discovery. Fixed candidate plan in experiments/reversal-validation-2022-23.json. Coverage reads only existing 2022–2023 sources plus frozen discovery warm-up. Acquire checks existing hash-verified files, downloads missing enclosing hours into local/reversal-validation-2022-23, using existing provider retry/cooldown controls. No directional output until explicit validate mode and frozen technical coverage identity. Source calendar: official Nasdaq 2022/2023 PDFs in plan; EUR provisional weekdays. Validation uses original two cost replay functions. No stop, size, account simulation, or holdout access. No actual historical run performed remotely.

    Set-Location C:\GoldEdge
    $env:GOLDEDGE_REGISTRY_DB = 'C:\GoldEdge\local\registry.sqlite3'
    & .\.venv\Scripts\python.exe -m unittest discover -s tests -p test_reversal_validation.py -v
    & .\.venv\Scripts\python.exe -u -m goldedge.reversal_validation coverage --local C:\GoldEdge\local --source C:\GoldEdge\local\ohlc-screen-30-manual-001 --confirm-authorized
    & .\.venv\Scripts\python.exe -u -m goldedge.reversal_validation acquire --local C:\GoldEdge\local --source C:\GoldEdge\local\ohlc-screen-30-manual-001 --workers 8 --confirm-authorized
    & .\.venv\Scripts\python.exe -u -m goldedge.reversal_validation validate --local C:\GoldEdge\local --source C:\GoldEdge\local\ohlc-screen-30-manual-001 --confirm-authorized

Start with coverage only; inspect before downloading. Acquisition caches are resumable; unresolved provider files are not treated as closures. Validation is once-only, and an insufficient-coverage instrument is blocked. No 2024+ request is permitted.
