@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -m genesis context
) else (
  python -m genesis context
)
if errorlevel 1 (
  echo Start fehlgeschlagen. Python ab 3.10 verwenden. Hinweise in README.md.
  pause
  exit /b 1
)
start "" "runs\kontext-20261229\bericht.html"
