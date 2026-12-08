"""Compile les éditions dans une copie temporaire, hors des sources du livre."""

import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BUILD_FILES = ("Makefile", "main.tex", "config.tex", "book.yml")
BUILD_DIRS = ("chapter", "appendix", "img", "tools")
PROPOSAL_EXTENSIONS = {
    "chapter": {".tex"},
    "appendix": {".tex"},
    "img": {".tex", ".png", ".jpg", ".jpeg"},
}


def apply_proposal(proposal: Path, destination: Path) -> None:
    if not proposal.is_dir():
        raise ValueError(f"Proposition introuvable : {proposal}")
    for source in proposal.rglob("*"):
        if source.is_symlink() or getattr(source, "is_junction", lambda: False)():
            raise ValueError(f"Lien interdit dans la proposition : {source}")
        if source.is_dir():
            continue
        path = source.relative_to(proposal)
        if len(path.parts) < 2 or path.suffix.lower() not in PROPOSAL_EXTENSIONS.get(path.parts[0], set()):
            raise ValueError(f"Fichier inattendu dans la proposition : {path}")
        target = destination / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Dossier où conserver les éditions et le journal")
    parser.add_argument("--proposal", type=Path, help="Arborescence à superposer aux sources")
    parser.add_argument("--image", default="latex_builder", help="Nom de l’image Docker de compilation locale")
    args = parser.parse_args()
    output = args.output.resolve()

    try:
        output.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="alan-apercu-") as directory:
            build = Path(directory)
            for name in BUILD_FILES:
                shutil.copy2(ROOT / name, build / name)
            for name in BUILD_DIRS:
                shutil.copytree(
                    ROOT / name, build / name,
                    ignore=shutil.ignore_patterns("*.pdf", "*.aux", "*.log", "*.out", "__pycache__", "screenshot"),
                )
            if args.proposal is not None:
                apply_proposal(args.proposal.resolve(), build)

            print(f"Compilation Docker ; journal : {output / 'compilation.log'}", flush=True)
            with (output / "compilation.log").open("w", encoding="utf-8") as log:
                subprocess.run(
                    [
                        "docker", "run", "--rm", "--pull=never", "--network=none",
                        "--mount", f"type=bind,source={build},target=/data",
                        args.image, "make", "all",
                    ],
                    check=True, stdout=log, stderr=subprocess.STDOUT,
                )
            for name in ("aventures.pdf", "aventures.epub"):
                artifact = build / name
                if not artifact.is_file() or artifact.stat().st_size == 0:
                    raise ValueError(f"Sortie absente ou vide : {name}")
            for name in ("aventures.pdf", "aventures.epub"):
                shutil.copy2(build / name, output / name)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Échec de l’aperçu : {error}\n")
    print(f"PDF et EPUB disponibles dans {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
