"""Prépare une piste audio et la transcrit via l’API OpenAI."""

import argparse
import csv
import json
import os
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

from separer_media import split_audio


MODEL = "gpt-transcribe"
MAX_UPLOAD_BYTES = 24_000_000  # Marge sous la limite API de 25 Mo.
SEGMENT_SECONDS = 120


def prepare_audio(source: Path, output: Path, track: int) -> Path:
    directory = output / "audio"
    manifest = directory / "audio-segments.csv"
    stat = source.stat()
    identity = {
        "source": str(source), "size": stat.st_size, "modified_ns": stat.st_mtime_ns,
        "track": track, "segment_seconds": SEGMENT_SECONDS, "max_bytes": MAX_UPLOAD_BYTES,
        "model": MODEL,
    }
    if directory.exists():
        if json.loads((directory / "source.json").read_text(encoding="utf-8")) != identity:
            raise ValueError("Audio déjà préparé pour une autre source ou d’autres réglages : change --output-dir.")
        return manifest

    with tempfile.TemporaryDirectory(prefix="preparation-", dir=output) as temp:
        staging = Path(temp) / "audio"
        staging.mkdir()
        audio = staging / "audio.m4a"
        subprocess.run(
            [
                "ffmpeg", "-nostdin", "-v", "error", "-i", str(source),
                "-map", f"0:a:{track}", "-map_metadata", "-1",
                "-ac", "1", "-ar", "16000", "-c:a", "aac", "-b:a", "64k", str(audio),
            ],
            check=True,
        )
        split_audio(audio, MAX_UPLOAD_BYTES, segment_seconds=SEGMENT_SECONDS)
        audio.unlink()
        (staging / "source.json").write_text(json.dumps(identity), encoding="utf-8")
        staging.rename(directory)
    return manifest


def load_chunks(manifest: Path) -> list[dict]:
    chunks = []
    with manifest.open(encoding="utf-8", newline="") as file:
        for name, start, end in csv.reader(file):
            path = manifest.parent / name
            start, end = float(start), float(end)
            if Path(name).name != name or path.suffix != ".m4a" or start < 0 or end <= start:
                raise ValueError(f"Extrait invalide dans le manifeste : {name}")
            if not 0 < path.stat().st_size <= MAX_UPLOAD_BYTES:
                raise ValueError(f"Taille d’extrait invalide : {name}")
            chunks.append({"file": name, "start": start, "end": end})
    if not chunks:
        raise ValueError("Aucun extrait audio à transcrire.")
    return chunks


def transcribe_chunk(client, directory: Path, chunk: dict) -> dict:
    audio = directory / chunk["file"]
    cache = audio.with_suffix(".openai.json")
    if cache.exists():
        result = json.loads(cache.read_text(encoding="utf-8"))
    else:
        with audio.open("rb") as file:
            response = client.post(
                "https://api.openai.com/v1/audio/transcriptions",
                data={"model": MODEL, "languages[]": "fr",
                      "prompt": "Partie de Donjons & Dragons en français. Noms possibles : Destos, Kael, Morrÿs, Obélik, Azaka, Firefinger."},
                files={"file": (audio.name, file, "audio/mp4")},
            )
        response.raise_for_status()
        result = response.json()
        if not isinstance(result.get("text"), str):
            raise ValueError(f"Réponse sans texte pour {audio.name}.")
        partial = cache.with_suffix(".part")
        partial.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
        partial.replace(cache)
        print(f"Transcrit : {audio.name}", flush=True)
    return {**chunk, "text": result["text"].strip()}


def timestamp(seconds: float) -> str:
    total_ms = round(seconds * 1000)
    total_seconds, ms = divmod(total_ms, 1000)
    minutes, s = divmod(total_seconds, 60)
    h, m = divmod(minutes, 60)
    return f"{h:02}:{m:02}:{s:02}.{ms:03}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Fichier vidéo ou audio")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--audio-track", type=int, default=0, help="Index de piste audio (à partir de 0)")
    parser.add_argument("--prepare-only", action="store_true", help="Préparer sans envoyer l’audio")
    args = parser.parse_args()
    if args.audio_track < 0:
        parser.error("--audio-track doit être positif ou nul")

    source = args.source.expanduser().resolve()
    output = args.output_dir.expanduser().resolve()
    try:
        output.mkdir(parents=True, exist_ok=True)
        manifest = prepare_audio(source, output, args.audio_track)
        chunks = load_chunks(manifest)
        print(f"{len(chunks)} extrait(s) prêts : {manifest}", flush=True)
        if args.prepare_only:
            return 0
        key = os.environ.get("OPENAI_API_KEY", "").strip()
        if not key:
            raise ValueError("OPENAI_API_KEY est absente : aucun extrait n’a été envoyé.")

        with httpx.Client(headers={"Authorization": f"Bearer {key}"}, timeout=180) as client:
            def transcribe(chunk):
                return transcribe_chunk(client, manifest.parent, chunk)

            # Valider l’accès avant de lancer plusieurs envois en parallèle.
            segments = [transcribe(chunks[0])]
            with ThreadPoolExecutor(max_workers=4) as pool:
                segments.extend(pool.map(transcribe, chunks[1:]))
        for segment in segments:
            segment["start_timestamp"] = timestamp(segment["start"])
            segment["end_timestamp"] = timestamp(segment["end"])
        transcript = "\n".join(
            f"[{s['start_timestamp']} --> {s['end_timestamp']}] {s['text']}" for s in segments
        )
        (output / "transcription_timestamped.txt").write_text(transcript + "\n", encoding="utf-8")
        (output / "transcription.json").write_text(json.dumps({
            "model": MODEL, "timestamp_granularity": "chunk", "segments": segments,
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Transcription impossible : {error}\n")
    except httpx.HTTPStatusError as error:
        parser.exit(1, f"API OpenAI : HTTP {error.response.status_code}.\n")
    except httpx.RequestError as error:
        parser.exit(1, f"Communication avec l’API OpenAI impossible : {error}\n")
    print(f"Transcription enregistrée dans {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
