@echo off
cd /d "%~dp0"

if not exist .venv (
    echo Eerste keer: installatie wordt gestart ...
    set "PY=python"
    where python >nul 2>nul || set "PY=py"
    %PY% -m venv .venv
    if errorlevel 1 (
        echo Maken van de Python-omgeving is mislukt.
        pause
        exit /b 1
    )
)

echo Pakketten controleren ...
.venv\Scripts\python -m pip install --quiet --upgrade pip
.venv\Scripts\pip install --quiet -r requirements.txt
if errorlevel 1 (
    echo Installatie van pakketten mislukt.
    pause
    exit /b 1
)

.venv\Scripts\python webgui.py
pause
