@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PYTHONUTF8=1"
set "GENPY=python"
if exist ".venv\Scripts\python.exe" set "GENPY=.venv\Scripts\python.exe"
echo Genesis darf bis zu fuenf weitere lokale Fragen stellen.
"%GENPY%" -m genesis doors --seed 20261229 --steps 5
if errorlevel 1 (
  echo Bitte die Meldung oben pruefen. Python ab 3.10, empfohlen 3.13.
  pause
  exit /b 1
)
start "" "runs\fragen-20261229\labor.html"
