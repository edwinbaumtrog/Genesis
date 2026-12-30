@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PYTHONUTF8=1"
set "GENPY=python"
if exist ".venv\Scripts\python.exe" set "GENPY=.venv\Scripts\python.exe"
echo Genesis lernt ab dem letzten Stand fuer 600 Schritte weiter.
"%GENPY%" -m genesis world --seed 20261229 --steps 600
if errorlevel 1 (
  echo Bitte die Meldung oben pruefen. Python ab 3.10, empfohlen 3.13.
  pause
  exit /b 1
)
start "" "runs\welt-replay-20261229\labor.html"
