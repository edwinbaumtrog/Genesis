@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if not exist "runs\blind-20261229\labor.html" (
  echo Kein Versuch gefunden. Bitte zuerst Start-Genesis-Training.cmd starten.
  pause
  exit /b 1
)
start "" "runs\blind-20261229\labor.html"
