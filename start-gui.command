#!/usr/bin/env bash
# Start de webinterface door deze map te openen in Terminal (dubbelklik op macOS).
cd "$(dirname "$0")" || exit 1

if [ ! -d .venv ]; then
    echo "Eerste keer: installatie wordt gestart ..."
    python3 -m venv .venv || exit 1
    echo "Installatie voltooid."
fi

echo "Pakketten controleren ..."
.venv/bin/pip install --quiet --upgrade pip
.venv/bin/pip install --quiet -r requirements.txt || { echo "Installatie van pakketten mislukt."; exit 1; }

exec .venv/bin/python webgui.py
