#!/usr/bin/env bash
# Installeer de transcriptie-tool lokaal (macOS en Linux).
# Gebruik:  ./install.sh

set -e
cd "$(dirname "$0")"

echo "=== Transcriptie-tool installeren ==="

if ! command -v python3 >/dev/null 2>&1; then
    echo "FOUT: python3 niet gevonden."
    echo "  macOS: installeer via 'brew install python' of https://www.python.org/downloads/"
    exit 1
fi
echo "Python: $(python3 --version)"

echo "Virtuele omgeving aanmaken in .venv ..."
python3 -m venv .venv
source .venv/bin/activate
pip install --quiet --upgrade pip
pip install --quiet -r requirements.txt
echo "Python-pakketten geïnstalleerd."

if ! command -v ffmpeg >/dev/null 2>&1; then
    if [[ "$OSTYPE" == "darwin"* ]] && command -v brew >/dev/null 2>&1; then
        echo "ffmpeg ontbreekt — installeren via Homebrew ..."
        brew install ffmpeg
    else
        echo "LET OP: ffmpeg is niet gevonden."
        echo "  macOS:  brew install ffmpeg   (Homebrew: https://brew.sh)"
        echo "  Linux:  sudo apt install ffmpeg"
        echo
        echo "Zonder ffmpeg werken alleen .wav-bestanden; gebruik anders imageio-ffmpeg (staat al in requirements.txt)."
    fi
else
    echo "ffmpeg: gevonden."
fi

cat <<'EINDE'

=== Installatie voltooid! ===

Activeer de omgeving en transcribeer je eerste bestand:

    source .venv/bin/activate
    python transcribe.py opname.m4a

Handige opties:

    python transcribe.py ./opnames --language nl --formats txt srt
    python transcribe.py --list-models

Tip: het model (standaard: small, ~500 MB) wordt bij de eerste run één keer
gedownload en daarna lokaal hergebruikt. Voor Nederlands is small of groter
aanbevolen.
EINDE
