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
".venv\Scripts\python.exe" -m unittest discover -s tests -v
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m goldedge smoke
if errorlevel 1 exit /b 1
echo GoldEdge research workspace ready.
