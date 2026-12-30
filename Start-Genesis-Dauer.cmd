@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PYTHONUTF8=1"
set "GENPY=python"
if exist ".venv\Scripts\python.exe" set "GENPY=.venv\Scripts\python.exe"
echo Stoppen: Strg+C. Das Fenster nicht einfach schliessen.
"%GENPY%" -m genesis world --seed 20261229 --continuous
if errorlevel 1 (
  echo Bitte die Meldung oben pruefen. Python ab 3.10, empfohlen 3.13.
  pause
  exit /b 1
)
echo Gestoppt. Das Labor findest du unter runs\welt-replay-20261229\labor.html.
