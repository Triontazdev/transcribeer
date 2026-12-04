#!/usr/bin/env python3
"""Lokale webinterface voor de transcriptie-tool.

Start met:  python webgui.py
Opent daarna automatisch http://127.0.0.1:8555 in je browser.

De server luistert uitsluitend op je eigen computer (localhost) — je audio en
transcripties verlaten je machine niet. Anderen kunnen de tool gebruiken door
deze repository te klonen en zelf te starten.
"""

import os
import tempfile
import threading
import uuid
import webbrowser
from pathlib import Path

from flask import Flask, abort, redirect, render_template_string, request, send_file

try:
    from faster_whisper import WhisperModel
except ImportError:
    raise SystemExit("faster-whisper ontbreekt. Run eerst: ./install.sh")

from transcribe import SUPPORTED_EXTENSIONS, patch_av_open, to_srt, to_vtt

HOST = "127.0.0.1"
PORT = int(os.environ.get("PORT", "8555"))
MAX_UPLOAD_MB = 500

MODELS = {
    "tiny": "tiny — snelst (±75 MB)",
    "base": "base — snel (±145 MB)",
    "small": "small — aanbevolen (±500 MB)",
    "medium": "medium — nauwkeurig (±1,5 GB)",
    "large-v3": "large-v3 — nauwkeurigst (±3 GB)",
}
LANGUAGES = [
    ("", "Automatisch detecteren"),
    ("nl", "Nederlands"),
    ("en", "Engels"),
    ("de", "Duits"),
    ("fr", "Frans"),
    ("es", "Spaans"),
    ("it", "Italiaans"),
    ("pt", "Portugees"),
]
FORMATS = ["txt", "srt", "vtt", "json"]

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_MB * 1024 * 1024

_model_cache = {}
_model_lock = threading.Lock()
_results = {}


def get_model(name: str) -> WhisperModel:
    with _model_lock:
        if name not in _model_cache:
            _model_cache[name] = WhisperModel(name, device="auto", compute_type="auto")
        return _model_cache[name]


STYLE = """
    body { font-family: -apple-system, 'Segoe UI', Roboto, sans-serif; max-width: 720px;
           margin: 3rem auto; padding: 0 1rem; color: #1a1a1a; background: #fafafa; }
    h1 { font-size: 1.6rem; }
    .card { background: #fff; border: 1px solid #e4e4e7; border-radius: 12px;
            padding: 1.5rem; margin: 1rem 0; box-shadow: 0 1px 3px rgba(0,0,0,.05); }
    .drop { border: 2px dashed #a1a1aa; border-radius: 10px; padding: 2rem;
            text-align: center; color: #52525b; cursor: pointer; }
    .drop.over { border-color: #2563eb; background: #eff6ff; }
    label { display: block; margin: .8rem 0 .3rem; font-weight: 600; font-size: .9rem; }
    select, input[type=text] { padding: .5rem; border: 1px solid #d4d4d8;
                               border-radius: 8px; font-size: 1rem; }
    fieldset { border: none; padding: 0; margin: 1rem 0; }
    .check { display: inline-flex; align-items: center; gap: .4rem; margin-right: 1rem; }
    button { background: #2563eb; color: #fff; border: none; border-radius: 8px;
             padding: .7rem 1.6rem; font-size: 1rem; cursor: pointer; margin-top: 1rem; }
    button:hover { background: #1d4ed8; }
    .note { color: #71717a; font-size: .85rem; }
    .waiting { display: none; margin-top: 1rem; color: #2563eb; font-weight: 600; }
    pre { white-space: pre-wrap; background: #f4f4f5; padding: 1rem;
          border-radius: 8px; font-size: .95rem; }
    a.btn { display: inline-block; background: #16a34a; color: #fff; text-decoration: none;
            border-radius: 8px; padding: .5rem 1.2rem; margin: .3rem .5rem .3rem 0; }
    .error { color: #dc2626; }
"""

BASE_HTML = """<!doctype html>
<html lang="nl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Transcribeer — lokale transcriptie</title>
<style>__STYLE__</style>
</head>
<body>
<h1>&#127908; Transcribeer</h1>
<p>Lokale transcriptie met Whisper. Je audio blijft op deze computer.</p>
__BODY__
<p class="note">De server luistert alleen op deze computer (127.0.0.1).
Eerste gebruik van een model: het wordt dan eenmalig gedownload, even geduld.</p>
</body>
</html>"""

FORM_HTML = BASE_HTML.replace("__BODY__", """
<div class="card">
<form id="form" action="/transcribeer" method="post" enctype="multipart/form-data">
  <div class="drop" id="drop">
    <input type="file" id="file" name="audio" accept=".m4a,.mp3,.wav,.flac,.ogg,.opus,.webm,.wma,.aac,audio/*" required hidden>
    <p><strong>Sleep hier je audiobestand</strong> of klik om te kiezen</p>
    <p class="note" id="filename"></p>
  </div>
  <label for="model">Model</label>
  <select name="model" id="model">__MODELS__</select>
  <label for="language">Taal</label>
  <select name="language" id="language">__LANGUAGES__</select>
  <fieldset>
    <label>Uitvoer</label>
    __FORMATS__
  </fieldset>
  <button type="submit">Transcribeer</button>
  <div class="waiting" id="waiting">&#9203; Bezig met transcriberen — dit kan even duren,
  vooral de eerste keer (model wordt dan gedownload). Sluit dit venster niet.</div>
</form>
</div>
<script>
const drop = document.getElementById('drop');
const file = document.getElementById('file');
const shown = document.getElementById('filename');
drop.addEventListener('click', () => file.click());
file.addEventListener('change', () => shown.textContent = file.files[0] ? file.files[0].name : '');
['dragover','dragenter'].forEach(e => drop.addEventListener(e, ev => { ev.preventDefault(); drop.classList.add('over'); }));
['dragleave','drop'].forEach(e => drop.addEventListener(e, ev => { ev.preventDefault(); drop.classList.remove('over'); }));
drop.addEventListener('drop', ev => { file.files = ev.dataTransfer.files; shown.textContent = file.files[0].name; });
document.getElementById('form').addEventListener('submit', () => {
  document.getElementById('waiting').style.display = 'block';
});
</script>
""").replace("__STYLE__", STYLE)

ERROR_HTML = BASE_HTML.replace("__BODY__", """
<div class="card"><p class="error">__MSG__</p>
<p><a href="/">Terug</a></p></div>
""").replace("__STYLE__", STYLE)


def error_page(message: str, status: int = 400):
    return render_template_string(ERROR_HTML.replace("__MSG__", message)), status


@app.errorhandler(413)
def too_large(_e):
    return error_page(f"Het bestand is groter dan {MAX_UPLOAD_MB} MB.", 413)


@app.route("/")
def index():
    models = "".join(f'<option value="{k}">{v}</option>' for k, v in MODELS.items())
    languages = "".join(f'<option value="{k}">{v}</option>' for k, v in LANGUAGES)
    formats = "".join(
        f'<span class="check"><input type="checkbox" name="formats" value="{f}" '
        f'{"checked" if f == "txt" else ""} id="fmt_{f}"><label for="fmt_{f}" style="font-weight:400;margin:0">{f.upper()}</label></span>'
        for f in FORMATS
    )
    html = (
        FORM_HTML.replace("__MODELS__", models)
        .replace("__LANGUAGES__", languages)
        .replace("__FORMATS__", formats)
    )
    return render_template_string(html)


@app.route("/transcribeer", methods=["POST"])
def transcribe():
    upload = request.files.get("audio")
    if not upload or not upload.filename:
        return error_page("Geen bestand ontvangen.")

    original = Path(upload.filename)
    if original.suffix.lower() not in SUPPORTED_EXTENSIONS:
        return error_page(
            f"Niet-ondersteund formaat: '{original.suffix}'. "
            f"Toegestaan: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )

    model_name = request.form.get("model", "small")
    if model_name not in MODELS:
        model_name = "small"
    language = request.form.get("language", "") or None
    formats = [f for f in request.form.getlist("formats") if f in FORMATS]
    if not formats:
        formats = ["txt"]

    workdir = Path(tempfile.mkdtemp(prefix="transcribeer-"))
    audio_path = workdir / original.name
    upload.save(audio_path)

    try:
        model = get_model(model_name)
        segments_iter, info = model.transcribe(
            str(audio_path),
            language=language,
            beam_size=5,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 500},
        )
        segments = list(segments_iter)
    except Exception as exc:
        return error_page(f"Transcriptie mislukt: {exc}", 500)

    plain = "".join(seg.text for seg in segments).strip()
    written = {}
    if "txt" in formats:
        p = workdir / f"{original.stem}.txt"
        p.write_text(plain + "\n", encoding="utf-8")
        written["Tekst (.txt)"] = p
    if "srt" in formats:
        p = workdir / f"{original.stem}.srt"
        p.write_text(to_srt(segments), encoding="utf-8")
        written["Ondertitels (.srt)"] = p
    if "vtt" in formats:
        p = workdir / f"{original.stem}.vtt"
        p.write_text(to_vtt(segments), encoding="utf-8")
        written["WebVTT (.vtt)"] = p
    if "json" in formats:
        import json as _json

        p = workdir / f"{original.stem}.json"
        data = {
            "bestand": original.name,
            "taal": info.language,
            "taal_kans": round(info.language_probability, 3),
            "duur_sec": round(info.duration, 2),
            "model": model_name,
            "segmenten": [
                {"start": round(s.start, 3), "einde": round(s.end, 3), "tekst": s.text.strip()}
                for s in segments
            ],
            "tekst": plain,
        }
        p.write_text(_json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        written["JSON (.json)"] = p

    result_id = uuid.uuid4().hex
    _results[result_id] = written

    links = "".join(
        f'<a class="btn" href="/download/{result_id}/{p.name}">&#11015; {label}</a>'
        for label, p in written.items()
    )
    meta = (
        f"<p><strong>{original.name}</strong> &middot; taal: {info.language} "
        f"({info.language_probability:.0%}) &middot; duur: {info.duration:.0f}s "
        f"&middot; model: {model_name}</p>"
    )
    body = (
        '<div class="card">'
        + meta
        + f"<pre>{plain if plain else '(geen spraak gedetecteerd)'}</pre>"
        + links
        + '<p><a href="/">&#8592; Nog een bestand transcriberen</a></p>'
        + "</div>"
    )
    html = BASE_HTML.replace("__BODY__", body).replace("__STYLE__", STYLE)
    return render_template_string(html)


@app.route("/download/<result_id>/<path:name>")
def download(result_id, name):
    files = _results.get(result_id)
    if not files:
        abort(404)
    for label, path in files.items():
        if path.name == name:
            return send_file(path, as_attachment=True, download_name=path.name)
    abort(404)


if __name__ == "__main__":
    patch_av_open()
    print(f"Webinterface gestart op http://{HOST}:{PORT}")
    print("Stoppen: Ctrl+C in dit venster")
    threading.Timer(1.5, lambda: webbrowser.open(f"http://{HOST}:{PORT}")).start()
    app.run(host=HOST, port=PORT, debug=False)
