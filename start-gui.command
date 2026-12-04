#!/usr/bin/env bash
# Start de webinterface door deze map te openen in Terminal (dubbelklik op macOS).
cd "$(dirname "$0")" || exit 1

if [ ! -d .venv ]; then
    echo "Eerste keer: installatie wordt gestart ..."
    python3 -m venv .venv || exit 1
    .venv/bin/pip install --quiet --upgrade pip
    .venv/bin/pip install --quiet -r requirements.txt || exit 1
    echo "Installatie voltooid."
fi

exec .venv/bin/python webgui.py
