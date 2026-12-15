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

Séparer l'audio et la vidéo (FFmpeg et ffprobe doivent être dans le `PATH`) :

```powershell
python sessions/separer_media.py "sessions/2026-12-15 19-01-19.mp4"
```

Cette commande produit `audio-piste-1.m4a` et `video-sans-audio.mkv` dans le
dossier daté à côté de la source. La vidéo et une piste audio déjà en AAC sont
copiées sans réencodage ; les autres codecs audio sont convertis en AAC.
Si l'audio dépasse 90 Mo (90 000 000 octets), il est exporté en parties
numérotées de 90 Mo maximum, avec un CSV donnant leurs débuts et fins en
secondes sur la piste d'origine. Le découpage conserve l'AAC sans réencodage.
`--audio-track 1` sélectionne la deuxième piste audio.

Pour découper un fichier déjà extrait sans refaire la vidéo, ajoute
`--audio-only` et indique le dossier de sortie :

```powershell
python sessions/separer_media.py "sessions/2026-12-15/audio-piste-1.m4a" --audio-only --output-dir "sessions/2026-12-15"
```

Le fichier source est conservé et les fichiers existants ne sont pas écrasés.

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

## Transcription OpenAI

Dans OpenCode, utilise `/campagne-transcrire "sessions/2026-12-15 19-01-19.mp4"`.
Depuis la racine du dépôt, l’équivalent direct est :

```powershell
python sessions/transcrire_openai.py "sessions/2026-12-15 19-01-19.mp4" --output-dir "sessions/2026-12-15/openai"
```

Il faut FFmpeg, `httpx` (fourni par `requirements.txt`) et une clé d’un projet
API OpenAI avec facturation, disponible dans `OPENAI_API_KEY`. La connexion
ChatGPT dans OpenCode ne fournit pas cet accès API. `--prepare-only` prépare
les fichiers mono AAC sans faire d’appel API. `--audio-track 1` sélectionne
la deuxième piste, si elle existe.

Les extraits durent environ deux minutes et sont vérifiés sous la limite de
25 Mo. Le CSV dans `audio/` donne leurs positions dans l’enregistrement ;
`transcription_timestamped.txt` et `transcription.json` reprennent ces
positions. `gpt-transcribe` renvoie le texte de chaque extrait, sans
horodatage par réplique ni identification des locuteurs. Relancer la même
commande réutilise les réponses déjà reçues. Utiliser un autre dossier pour
une autre source ou un autre réglage.
