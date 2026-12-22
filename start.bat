@echo off
setlocal
cd /d "%~dp0"

echo ========================================
echo    Starting Kelasa Connect...
echo ========================================

if not exist ".venv\Scripts\python.exe" (
    echo [1/4] Creating virtual environment...
    python -m venv .venv || py -m venv .venv
)

echo [2/4] Ensuring dependencies are installed...
".venv\Scripts\python.exe" -m pip install -q -r backend\requirements.txt

if not exist "backend\instance\kelasa_connect.db" (
    echo [3/4] Seeding initial demo database...
    ".venv\Scripts\python.exe" backend\scripts\seed_data.py
) else (
    echo [3/4] Database already exists. Skipping seed.
)

echo [4/4] Opening browser and starting server...
start "" "http://127.0.0.1:5000"
".venv\Scripts\python.exe" backend\run.py
pause
