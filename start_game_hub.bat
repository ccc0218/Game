@echo off
cd /d "%~dp0"
echo Starting Game Studio Hub...
start "" http://127.0.0.1:8765/
if exist "games\crispy-squishy\.venv\Scripts\python.exe" (
  "games\crispy-squishy\.venv\Scripts\python.exe" server.py
) else (
  python server.py
)
pause
