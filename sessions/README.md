# D&D Session Extractor

## Installation

Python 3.11 ou 3.12 est conseillé.

```bat
py -3.12 -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

## Utilisation

Place la vidéo dans le dossier courant, c'est-à-dire le dossier depuis lequel
la commande est exécutée, puis indique simplement son nom :

```bat
python main.py "2026-09-29 19-01-48.mkv"
```

Le nom du fichier permet de déterminer automatiquement la date `2026-09-29`.
Les résultats sont écrits dans `sessions/2026-09-29`, à côté du script.
L’option `--output-dir` remplace ce chemin par un dossier de ton choix :

```bat
python main.py "2026-09-29 19-01-48.mkv" --output-dir "..\.atelier\2026-09-29\extraction"
```

Résultats :

```text
2026-09-29\
  transcription.txt
  transcription_timestamped.txt
  transcription.json
  screenshots.txt
  screenshots.json
  screenshots\
    00h00m00s.jpg
    ...
```

Un chemin absolu ou relatif peut également être fourni si la vidéo se trouve
dans un sous-dossier :

```bat
python main.py ".\videos\2026-09-29 19-01-48.mkv"
```

## Modes

Screenshots seulement :

```bat
python main.py "2026-09-29 19-01-48.mkv" --screenshots-only
```

Transcription seulement :

```bat
python main.py "2026-09-29 19-01-48.mkv" --transcription-only
```

## Tester le GPU avant un export complet

Depuis la racine du dépôt, teste les 45 premières secondes dans un dossier
distinct de l'export final. FFmpeg doit être disponible dans le `PATH` :

```powershell
python sessions/main.py "sessions/2026-12-08 19-07-25.mp4" --preview-seconds 45 --output-dir ".atelier/2026-12-08/test-gpu" --no-cpu-fallback
```

`--no-cpu-fallback` fait remonter les erreurs CUDA pour les captures comme pour
la transcription. Sans cette option, chaque étape peut reprendre sur CPU
indépendamment. Si NVDEC fonctionne mais que Whisper échoue, conserve le
décodage vidéo GPU et lance Whisper directement sur CPU :

```powershell
python sessions/main.py "sessions/2026-12-08 19-07-25.mp4" --image-device cuda --device cpu
```

## Détection des images

Les paramètres sont regroupés en haut de `main.py`.

- `CHANGE_THRESHOLD` : diminuer cette valeur si certains changements ne sont
  pas détectés.
- `STABLE_THRESHOLD` : tolérance utilisée pendant la stabilisation de la
  nouvelle scène.
- `STABLE_FOR_SECONDS` : durée pendant laquelle la nouvelle scène doit rester
  stable.
- `MIN_SECONDS_BETWEEN_SHOTS` : délai minimal entre deux captures.
- `DETECTION_ROI` : permet de ne surveiller que la zone Roll20 et d'ignorer les
  webcams ou le chat.

Par défaut, la vidéo entière est surveillée.
