"""Extrait une piste audio et une vidéo muette avec FFmpeg."""

import argparse
import json
import math
import re
import subprocess
import tempfile
from pathlib import Path


MAX_AUDIO_BYTES = 90_000_000


def split_audio(audio: Path, max_bytes: int = MAX_AUDIO_BYTES,
                segment_seconds: float | None = None) -> list[Path]:
    size = audio.stat().st_size
    if segment_seconds is None and size <= max_bytes:
        return [audio]

    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(audio)],
        capture_output=True, text=True, check=True,
    )
    duration = float(probe.stdout.strip())
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("Durée audio invalide.")
    # Une marge évite un dernier fichier réduit à un paquet AAC à la frontière.
    target_seconds = (duration + 1) / math.ceil(size / max_bytes)
    segment_seconds = target_seconds if segment_seconds is None else min(segment_seconds, target_seconds)
    pattern = f"{audio.stem}-partie-%03d.m4a"
    manifest = f"{audio.stem}-segments.csv"

    while segment_seconds >= 0.001:
        with tempfile.TemporaryDirectory(prefix="segments-", dir=audio.parent) as directory:
            parts_dir = Path(directory)
            subprocess.run(
                [
                    "ffmpeg", "-nostdin", "-v", "error", "-i", str(audio),
                    "-map", "0:a:0", "-c:a", "copy", "-f", "segment",
                    "-segment_time", str(segment_seconds), "-reset_timestamps", "1",
                    "-segment_start_number", "1",
                    "-segment_list", manifest, "-segment_list_type", "csv", pattern,
                ],
                check=True, cwd=parts_dir,
            )
            parts = sorted(parts_dir.glob("*.m4a"))
            if not parts:
                raise ValueError("FFmpeg n'a produit aucun segment audio.")
            if all(0 < part.stat().st_size <= max_bytes for part in parts):
                return [
                    path.rename(audio.parent / path.name)
                    for path in [*parts, parts_dir / manifest]
                ]
        # Le débit peut varier : vérifier les tailles réelles et raccourcir si nécessaire.
        segment_seconds /= 2
    raise ValueError(f"Impossible de produire des segments audio de {max_bytes} octets ou moins.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Fichier vidéo, ou fichier audio avec --audio-only")
    parser.add_argument("--output-dir", type=Path, help="Dossier de sortie")
    parser.add_argument("--audio-track", type=int, default=0,
                        help="Numéro de la piste audio, à partir de 0")
    parser.add_argument("--audio-only", action="store_true", help="Exporter l'audio sans créer de vidéo muette")
    args = parser.parse_args()
    if args.audio_track < 0:
        parser.error("--audio-track doit être positif ou nul")

    source = args.source.expanduser().resolve()
    if not source.is_file():
        parser.error(f"Fichier introuvable : {source}")
    date = re.search(r"(?<!\d)\d{4}-\d{2}-\d{2}(?!\d)", source.stem)
    output = args.output_dir or source.parent / (date.group() if date else source.stem)
    output = output.expanduser().resolve()
    audio = output / f"audio-piste-{args.audio_track + 1}.m4a"
    video = output / "video-sans-audio.mkv"

    try:
        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries",
             "stream=index,codec_type,codec_name", "-of", "json", str(source)],
            capture_output=True, text=True, check=True,
        )
        streams = json.loads(probe.stdout).get("streams", [])
        if not args.audio_only and not any(stream["codec_type"] == "video" for stream in streams):
            raise ValueError("Aucune piste vidéo dans le fichier source.")
        audio_streams = [stream for stream in streams if stream["codec_type"] == "audio"]
        if args.audio_track >= len(audio_streams):
            raise ValueError(f"Piste audio {args.audio_track} introuvable ({len(audio_streams)} piste(s)).")
        if not args.audio_only and video.exists():
            raise FileExistsError(f"Le fichier existe déjà : {video}")
        audio_stream = audio_streams[args.audio_track]
        audio_encoding = ["-c:a", "copy"] if audio_stream["codec_name"] == "aac" else [
            "-c:a", "aac", "-b:a", "128k",
        ]
        output.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="separation-", dir=output) as directory:
            temp_audio = Path(directory) / audio.name
            temp_video = Path(directory) / video.name
            command = [
                "ffmpeg", "-nostdin", "-v", "error", "-i", str(source),
                "-map", f"0:{audio_stream['index']}", *audio_encoding, str(temp_audio),
            ]
            if not args.audio_only:
                command.extend(["-map", "0:V:0", "-c:v", "copy", str(temp_video)])
            subprocess.run(command, check=True)
            exports = split_audio(temp_audio)
            if not args.audio_only:
                exports.append(temp_video)
            for path in exports:
                target = output / path.name
                if target.exists():
                    raise FileExistsError(f"Le fichier existe déjà : {target}")
            for path in exports:
                target = path.rename(output / path.name)
                print(target)
    except FileNotFoundError as error:
        parser.exit(1, f"Extraction impossible : {error}. Vérifie que FFmpeg et ffprobe sont dans le PATH.\n")
    except subprocess.CalledProcessError as error:
        parser.exit(1, f"Extraction impossible : {getattr(error, 'stderr', None) or error}\n")
    except (OSError, ValueError) as error:
        parser.exit(1, f"Extraction impossible : {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
