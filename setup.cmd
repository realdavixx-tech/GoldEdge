@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3.13 -m venv --without-pip .venv
    if errorlevel 1 (
        echo Install official 64-bit CPython 3.13 with its py launcher, then rerun setup.
        exit /b 1
    )
)
".venv\Scripts\python.exe" -c "import struct,sys; print(sys.version); sys.exit(0 if sys.version_info[:2] == (3,13) and struct.calcsize('P') == 8 else 1)"
if errorlevel 1 exit /b 1
set "GOLDEDGE_TEST_DIR=%~dp0local\workspace\setup-test-%RANDOM%-%RANDOM%"
if exist "%GOLDEDGE_TEST_DIR%" exit /b 1
mkdir "%GOLDEDGE_TEST_DIR%"
if errorlevel 1 exit /b 1
set "GOLDEDGE_REGISTRY_DB=%GOLDEDGE_TEST_DIR%\registry.sqlite3"
".venv\Scripts\python.exe" -B -m unittest discover -s tests -v
if errorlevel 1 exit /b 1
echo GoldEdge synthetic tests passed. No live registry used.
