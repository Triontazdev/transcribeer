# Lokale Transcriptie Tool

Zet audio om naar tekst met Whisper — volledig lokaal, geen cloud, geen API-keys.

## Ondersteunde formaten
`.m4a`, `.mp3`, `.wav`, `.flac`, `.ogg`, `.opus`, `.webm`, `.wma`, `.aac`

## Installatie

Vereist: Python 3.9+ en [ffmpeg](https://ffmpeg.org) (of laat `imageio-ffmpeg` meekomen via pip).

### macOS / Linux (aanbevolen)

```bash
git clone https://github.com/Triontazdev/transcribeer
cd transcribeer
./install.sh
```

Het script maakt een virtuele omgeving (`.venv`), installeert alle pakketten en checkt of ffmpeg aanwezig is. Daarna:

```bash
source .venv/bin/activate
python transcribe.py opname.m4a
```

### Handmatig

```bash
pip install -r requirements.txt
```

Op macOS installeer je ffmpeg zo (eenmalig):

```bash
brew install ffmpeg        # Homebrew: https://brew.sh
```

Zonder systeem-ffmpeg werkt ook imageio-ffmpeg (wordt automatisch gebruikt), maar bij voorkeur gewoon via brew.

Op een Mac met Apple Silicon (M1/M2/M3/M4) draait de tool prima op CPU; het `small`-model haalt daar ruim realtime-snelheid.

### Windows

Dubbelklik op **`install.bat`** in de uitgepakte map. Daarna start je de interface door te dubbelklikken op **`start-gui.bat`** (bij de eerste keer: rechtermuisklik → Openen als Windows om bevestiging vraagt).

Handmatig gaat zo (in de Opdrachtprompt, in de map van de tool):

```bat
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python webgui.py
```

Installeer ffmpeg eenmalig via `winget install ffmpeg`.

## Webinterface (aanbevolen)

Geen zin in Terminal? Start de webinterface:

```bash
python webgui.py
```

Of op macOS: **dubbelklik op `start-gui.command`** in Finder. Je browser opent automatisch `http://127.0.0.1:8555` waar je:

- je audiobestand versleept of kiest
- model, taal en uitvoerformaten kiest
- de transcriptie leest en als `.txt`, `.srt`, `.vtt` of `.json` downloadt

De server luistert alleen op je eigen computer (127.0.0.1) — je audio verlaat je machine niet.

## Gebruik via de terminal

```bash
# Eén bestand → tekst (standaardmodel: small)
python transcribe.py opname.m4a

# Met taal en ondertiteling
python transcribe.py opname.mp3 --language nl --formats txt srt

# Hele map in één keer
python transcribe.py ./opnames --formats txt json

# Eigen uitvoermap
python transcribe.py *.wav --output resultaten

# Beschikbare modellen
python transcribe.py --list-models
```

## Modellen

| Model | Grootte | Kenmerk |
|---|---|---|
| `tiny` | ~75 MB | snelst, minst nauwkeurig |
| `base` | ~145 MB | snel, redelijk |
| `small` | ~500 MB | goede balans (standaard) |
| `medium` | ~1,5 GB | nauwkeurig, trager |
| `large-v3` | ~3 GB | nauwkeurigst, traagst |

Het model wordt bij het eerste gebruik één keer gedownload en daarna lokaal hergebruikt. Voor Nederlands is `small` of groter aanbevolen; `tiny`/`base` zijn vooral geschikt om te testen.

## Uitvoerformaten

- `txt` — platte tekst (standaard)
- `srt` — ondertitels
- `vtt` — web-ondertitels
- `json` — segmenten met tijdcodes, taal en volledige tekst

## Opties

| Optie | Betekenis |
|---|---|
| `-m, --model` | modelgrootte (standaard `small`) |
| `-l, --language` | taalcode zoals `nl`, `en`; zonder deze optie wordt de taal automatisch gedetecteerd |
| `-o, --output` | uitvoermap (standaard: naast het audiobestand) |
| `-f, --formats` | combinatie van `txt srt vtt json` |
| `--no-vad` | stilte-filter uitzetten (handig bij muziek/metrale audio) |
| `--device` | `cpu` of `cuda` (NVIDIA GPU); standaard automatisch |
| `--beam-size` | hoger = nauwkeuriger maar trager (standaard 5) |

## Hoe het werkt

De tool gebruikt [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (CTranslate2-herimplementatie van OpenAI Whisper) en decodeert alle audioformaten via ffmpeg/PyAV. Alles blijft op je eigen machine.

## Voor anderen beschikbaar stellen

Deze repository is alles wat iemand nodig heeft. Deel de repo-link; de ontvanger doet:

```bash
git clone https://github.com/Triontazdev/transcribeer
cd transcribeer
./install.sh
```

en start daarna de webinterface: op macOS dubbelklik op `start-gui.command`, op Windows dubbelklik eerst op `install.bat` en daarna op `start-gui.bat`, of overal via de terminal `python webgui.py`.
