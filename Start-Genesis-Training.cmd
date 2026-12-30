@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -m genesis blind --blocks 600
) else (
  python -m genesis blind --blocks 600
)
if errorlevel 1 (
  echo Start fehlgeschlagen. Python ab 3.10 verwenden. Hinweise in README.md.
  pause
  exit /b 1
)
start "" "runs\blind-20261229\labor.html"
