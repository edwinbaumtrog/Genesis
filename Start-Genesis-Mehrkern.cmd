@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PYTHONUTF8=1"
set "GENPY=python"
if exist ".venv\Scripts\python.exe" set "GENPY=.venv\Scripts\python.exe"
echo Genesis 0.9 - Mehrkernvergleich und Lernversuch
echo Erwartet Python 3.13.1 wie in den gespeicherten G8-Daten.
set "REF="
for /d %%D in ("runs\g9-ziel-*") do if not defined REF set "REF=%%~fD"
if not defined REF goto error
"%GENPY%" -m genesis.goal_lab compare --workers auto --reference "%REF%"
if errorlevel 1 goto error
"%GENPY%" -m genesis.question_study --workers auto
if errorlevel 1 goto error
echo Fertig. Die neuen Daten liegen im Ordner runs.
pause
exit /b 0
:error
echo Abbruch: Bitte die Meldung oben oder das Referenzverzeichnis pruefen.
pause
exit /b 1
