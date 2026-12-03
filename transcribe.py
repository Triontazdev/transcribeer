#!/usr/bin/env python3
"""Lokale transcriptie-tool: zet audio (.m4a, .mp3, .wav, .flac, .ogg, .opus, .webm) om naar tekst.

Gebruikt faster-whisper (CTranslate2) — draait volledig lokaal, geen cloud, geen API keys.

Voorbeelden:
    python transcribe.py opname.m4a
    python transcribe.py opname.mp3 --model small --language nl
    python transcribe.py ./audio-map --formats txt srt json
    python transcribe.py *.wav --output resultaten
"""

import argparse
import json
import shutil
import sys
import time
from pathlib import Path

import faster_whisper.audio

try:
    import av
    from faster_whisper import WhisperModel
except ImportError:
    sys.exit("faster-whisper is niet geinstalleerd. Run: pip install -r requirements.txt")


def patch_av_open() -> None:
    """Compatibiliteit: nieuwere PyAV-versies ondersteunen 'metadata_errors' niet meer."""
    original_open = av.open

    def open_compat(*a, **kw):
        kw.pop("metadata_errors", None)
        return original_open(*a, **kw)

    av.open = open_compat
    faster_whisper.audio.av.open = open_compat

SUPPORTED_EXTENSIONS = {".m4a", ".mp3", ".wav", ".flac", ".ogg", ".opus", ".webm", ".wma", ".aac"}

MODEL_SIZES = {
    "tiny": "~75 MB, snelst, minst nauwkeurig",
    "base": "~145 MB, snel, redelijk",
    "small": "~500 MB, goede balans",
    "medium": "~1,5 GB, nauwkeurig, trager",
    "large-v3": "~3 GB, nauwkeurigst, traagst",
}


def find_ffmpeg() -> str | None:
    """Zoek ffmpeg: systeembreed, of de binary die met imageio-ffmpeg meekomt."""
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return None


def collect_files(inputs: list[str]) -> list[Path]:
    """Verzamel alle ondersteunde audiobestanden uit de opgegeven paden."""
    files: list[Path] = []
    for raw in inputs:
        path = Path(raw).expanduser()
        if path.is_dir():
            found = sorted(p for p in path.iterdir() if p.suffix.lower() in SUPPORTED_EXTENSIONS)
            if not found:
                print(f"Let op: geen audiobestanden gevonden in map {path}", file=sys.stderr)
            files.extend(found)
        elif path.is_file():
            if path.suffix.lower() in SUPPORTED_EXTENSIONS:
                files.append(path)
            else:
                print(
                    f"Let op: {path} heeft een niet-ondersteund formaat "
                    f"({', '.join(sorted(SUPPORTED_EXTENSIONS))})",
                    file=sys.stderr,
                )
        else:
            print(f"Let op: {path} bestaat niet", file=sys.stderr)
    return files


def format_timestamp(seconds: float, comma: bool = True) -> str:
    millis = int(round(seconds * 1000))
    hours, millis = divmod(millis, 3_600_000)
    minutes, millis = divmod(millis, 60_000)
    secs, millis = divmod(millis, 1000)
    sep = "," if comma else "."
    return f"{hours:02d}:{minutes:02d}:{secs:02d}{sep}{millis:03d}"


def to_srt(segments) -> str:
    lines = []
    for i, seg in enumerate(segments, start=1):
        lines.append(str(i))
        lines.append(f"{format_timestamp(seg.start)} --> {format_timestamp(seg.end)}")
        lines.append(seg.text.strip())
        lines.append("")
    return "\n".join(lines)


def to_vtt(segments) -> str:
    lines = ["WEBVTT", ""]
    for seg in segments:
        lines.append(f"{format_timestamp(seg.start, comma=False)} --> {format_timestamp(seg.end, comma=False)}")
        lines.append(seg.text.strip())
        lines.append("")
    return "\n".join(lines)


def write_outputs(out_dir: Path, stem: str, segments, info, formats: list[str]) -> list[Path]:
    written = []
    plain_text = "".join(seg.text for seg in segments).strip()

    if "txt" in formats:
        p = out_dir / f"{stem}.txt"
        p.write_text(plain_text + "\n", encoding="utf-8")
        written.append(p)
    if "srt" in formats:
        p = out_dir / f"{stem}.srt"
        p.write_text(to_srt(segments), encoding="utf-8")
        written.append(p)
    if "vtt" in formats:
        p = out_dir / f"{stem}.vtt"
        p.write_text(to_vtt(segments), encoding="utf-8")
        written.append(p)
    if "json" in formats:
        p = out_dir / f"{stem}.json"
        data = {
            "bestand": stem,
            "taal": info.language,
            "taal_kans": round(info.language_probability, 3),
            "duur_sec": round(info.duration, 2),
            "segmenten": [
                {"start": round(seg.start, 3), "einde": round(seg.end, 3), "tekst": seg.text.strip()}
                for seg in segments
            ],
            "tekst": plain_text,
        }
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        written.append(p)
    return written


def transcribe_file(model: WhisperModel, path: Path, out_dir: Path, args) -> bool:
    print(f"\n--- {path.name} ---")
    start = time.time()
    try:
        segments_iter, info = model.transcribe(
            str(path),
            language=args.language,
            beam_size=args.beam_size,
            vad_filter=args.vad,
            vad_parameters={"min_silence_duration_ms": 500},
        )
        segments = list(segments_iter)
    except Exception as exc:
        print(f"FOUT bij {path.name}: {exc}", file=sys.stderr)
        return False

    duration = info.duration
    elapsed = time.time() - start
    speed = duration / elapsed if elapsed > 0 else 0
    print(
        f"Taal: {info.language} ({info.language_probability:.0%}) | "
        f"Duur: {duration:.0f}s | Verwerkt in {elapsed:.0f}s ({speed:.1f}x realtime)"
    )

    written = write_outputs(out_dir, path.stem, segments, info, args.formats)
    preview = "".join(seg.text for seg in segments).strip()
    if preview:
        shown = preview[:200] + ("..." if len(preview) > 200 else "")
        print(f'Tekst: "{shown}"')
    else:
        print("Tekst: (geen spraak gedetecteerd)")
    for p in written:
        print(f"Opgeslagen: {p}")
    return True


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Transcribeer audio lokaal naar tekst met Whisper (geen cloud).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Modellen: " + " | ".join(f"{k} ({v})" for k, v in MODEL_SIZES.items()),
    )
    parser.add_argument("inputs", nargs="+", help="Audiobestand(en) of map met audiobestanden")
    parser.add_argument(
        "-m", "--model", default="small", choices=list(MODEL_SIZES),
        help="Modelgrootte (standaard: small)",
    )
    parser.add_argument(
        "-l", "--language", default=None,
        help="Taalcode, bijv. 'nl' of 'en'. Standaard: automatisch detecteren",
    )
    parser.add_argument(
        "-o", "--output", default=None, type=Path,
        help="Uitvoermap (standaard: zelfde map als het audiobestand)",
    )
    parser.add_argument(
        "-f", "--formats", nargs="+", default=["txt"], choices=["txt", "srt", "vtt", "json"],
        help="Uitvoerformaten (standaard: txt)",
    )
    parser.add_argument(
        "--beam-size", type=int, default=5, help="Beam size (hoger = nauwkeuriger, trager)"
    )
    parser.add_argument(
        "--vad", action="store_true", default=True,
        help="Stilte-filter aan (standaard aan)",
    )
    parser.add_argument("--no-vad", dest="vad", action="store_false", help="Stilte-filter uit")
    parser.add_argument("--device", default="auto", help="auto, cpu of cuda (standaard: auto)")
    parser.add_argument(
        "--list-models", action="store_true", help="Toon beschikbare modelgroottes en stop"
    )
    args = parser.parse_args()

    if args.list_models:
        for name, desc in MODEL_SIZES.items():
            print(f"  {name:10s} {desc}")
        return

    files = collect_files(args.inputs)
    if not files:
        sys.exit("Geen geldige audiobestanden gevonden.")

    if find_ffmpeg() is None:
        print(
            "Waarschuwing: geen ffmpeg gevonden. Installeer ffmpeg of: pip install imageio-ffmpeg",
            file=sys.stderr,
        )

    out_dir = args.output
    print(f"Model: {args.model} (eerste keer wordt het model gedownload)")
    patch_av_open()
    model = WhisperModel(args.model, device=args.device, compute_type="auto")

    ok = 0
    for f in files:
        target_dir = out_dir if out_dir else f.parent
        target_dir.mkdir(parents=True, exist_ok=True)
        if transcribe_file(model, f, target_dir, args):
            ok += 1

    print(f"\nKlaar: {ok}/{len(files)} bestand(en) getranscribeerd.")


if __name__ == "__main__":
    main()
