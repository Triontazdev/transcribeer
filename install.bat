@echo off
cd /d "%~dp0"

echo === Transcriptie-tool installeren (Windows) ===

set "PY=python"
where python >nul 2>nul || set "PY=py"
where %PY% >nul 2>nul
if errorlevel 1 (
    echo FOUT: Python niet gevonden. Installeer Python van https://www.python.org/downloads/
    echo Vink bij de installatie "Add Python to PATH" aan, en start dit bestand opnieuw.
    pause
    exit /b 1
)
echo Python gevonden.

if not exist .venv (
    echo Virtuele omgeving aanmaken in .venv ...
    %PY% -m venv .venv
    if errorlevel 1 goto :error
)

echo Python-pakketten installeren ...
.venv\Scripts\python -m pip install --quiet --upgrade pip
.venv\Scripts\pip install --quiet -r requirements.txt
if errorlevel 1 goto :error

where ffmpeg >nul 2>nul
if errorlevel 1 (
    echo LET OP: ffmpeg is niet gevonden.
    echo Installeer het eenmalig met:  winget install ffmpeg
    echo of download het van https://www.gyan.dev/ffmpeg/builds/
)

echo.
echo === Installatie voltooid! ===
echo Start de webinterface door te dubbelklikken op start-gui.bat
pause
exit /b 0

:error
echo Er ging iets mis bij de installatie. Stuur de foutmelding hierboven door.
pause
exit /b 1
