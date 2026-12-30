@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PYTHONUTF8=1"
set "GENPY=python"
if exist ".venv\Scripts\python.exe" set "GENPY=.venv\Scripts\python.exe"
echo Genesis 0.10 - Gedachtnistest mit automatischer Prozesszahl
echo 32 Lernlaeufe mit drei unabhaengigen Fortsetzungen. Neue Daten unter runs.
"%GENPY%" -m genesis.recall_study --workers auto
if errorlevel 1 goto error
echo Fertig. Der enthaltene Offline-Bericht zeigt die fest mitgelieferte Messung.
echo Mit --verify kann man die Lernwerte des eigenen Laufs nachrechnen.
pause
exit /b 0
:error
echo Abbruch: Bitte die Meldung oben pruefen. Python 3.10 oder neuer verwenden.
pause
exit /b 1
