# Atelier éditorial d’Alan pas riche

## Utiliser l’atelier dans OpenCode

Depuis la racine du dépôt :

```text
/campagne-session "sessions/2026-11-24 19-20-13.mp4"
/campagne-transcrire "sessions/2026-11-24 19-20-13.mp4"
/campagne-images 2026-11-24 — proposer une illustration pour la corniche
/campagne-integrer 2026-11-24 — intégrer uniquement une variante approuvée
```

Le coordinateur est `campagne`. Claude rédige, Gemini examine les captures,
OpenAI vérifie les faits et Copilot intervient sur l’outillage. Les modèles
assignés sont dans [`opencode.json`](opencode.json). Pour modifier ces choix,
utiliser un identifiant affiché par `opencode models`. Si un fournisseur
demande une connexion, passer par `/connect` dans OpenCode. Pour les visuels,
utiliser l’outil d’image d’OpenCode : le catalogue local propose notamment
Google Nano Banana. Si aucun modèle d’image n’est utilisable, l’atelier
conserve le brief et les références.

`campagne-transcription` prépare la piste audio, puis utilise l’API OpenAI
sur demande. Voir les [prérequis et sorties](sessions/README.md#transcription-openai).

La commande de session écrit le chapitre dans `chapter/`, met à jour
`chapter/9999_personnages.tex` et place les illustrations retenues dans
`img/<date>/`. Les modifications sont visibles dans le dépôt Git. La commande
d’intégration sert aux propositions préparées séparément et exige une
sélection explicite. GitHub Pages reste alimenté par le workflow existant
après une fusion sur `main`.

## Réglages et étapes locales

Prérequis : Python avec [`sessions/requirements.txt`](sessions/requirements.txt),
FFmpeg pour le décodage vidéo CUDA et les captures ponctuelles, et Docker pour
l’aperçu. Le modèle Faster-Whisper est téléchargé au premier usage s’il n’est
pas en cache. En cas d’échec CUDA, l’extracteur peut reprendre sur CPU ;
`--device cpu --image-device cpu` permet de démarrer directement sur CPU.
`CUDNN_BIN` peut désigner le dossier des DLL sur une autre machine Windows.

```powershell
python sessions/main.py "sessions/2026-11-24 19-20-13.mp4" --output-dir ".atelier/2026-11-24/extraction"
```

Le script transcrit la piste audio décodée par défaut et conserve les temps
de ses segments. Il ne fait pas de séparation automatique des locuteurs.
Pour une vidéo multipiste, inspecter d’abord les pistes avec `ffprobe`
et sélectionner ou isoler les pistes utiles avant de leur attribuer des
locuteurs. Ne pas supprimer des silences ou décaler une piste avant la
transcription sans reporter ce décalage. Les captures automatiques couvrent
des changements d’écran stables ; une capture ponctuelle peut compléter le
manifeste. Par exemple :

```powershell
ffmpeg -ss 00:25:10 -i "sessions/2026-11-24 19-20-13.mp4" -frames:v 1 ".atelier/2026-11-24/extraction/capture-00h25m10s.png"
```

Les vidéos et sorties d’extraction restent ignorées par Git. Les fichiers
complets sont traités localement. Le coordinateur demande ton accord avant
de lire des extraits privés ou des captures avec un modèle distant. Si tu
souhaites aussi garder les sorties hors de OneDrive, utilise un dossier de
sortie situé hors du dossier synchronisé. Vérifier l’horodatage dans la
vidéo quand une attribution ou un mouvement est contesté.

## Dossier d’une session

| Chemin sous `.atelier/<date>/` | Contenu |
|---|---|
| `extraction/` | Transcription et index des captures produits localement. Peut être remplacé par une extraction existante explicitement désignée. |
| `scenes.md` | Scènes, événements, révélations, extraits et questions. |
| `personnages.md`, `cartes.md` | Changements documentés avec références, ou liste vide motivée. Ces rapports, avec les chapitres, servent de mémoire chronologique privée. |
| `relecture.md`, `illustrations.md` | Relecture indépendante, briefs et références approuvées. |
| `proposition/`, `base/` | Fichiers proposés et copie initiale des fichiers existants, selon l’arborescence du livre. |
| `apercu/` | PDF, EPUB et journal de compilation. |

Partir de `chapter/9999_personnages.tex` et des chapitres antérieurs pour
la continuité. Avant de rendre un fait public, vérifier quand et à qui il a
été révélé. Pour une carte, garder les coordonnées et légendes dans le
calque TikZ. Une IA d’image peut styliser le fond à partir d’une référence
approuvée ; elle ne décide ni de la géographie ni du trajet. Vérifier aussi
les cartes dans chaque format : l’annexe PDF inclut actuellement Port
Nyanzaru seul, et les pages TikZ ne sont pas reprises telles quelles dans
l’EPUB.

## Compiler un aperçu

Construire l’image locale si `latex_builder` n’existe pas :

```powershell
docker build -t latex_builder .
```

Puis compiler dans une copie temporaire à partir d’un état propre :

```powershell
python tools/campagne_apercu.py ".atelier/2026-11-24/apercu"
```

Choisir un nouveau dossier de sortie pour garder plusieurs aperçus. Pour
tester une variante séparée, ajouter `--proposal` avec son dossier.
Contrôler la présence du chapitre, des illustrations et des références
attendues dans les éditions ; la réussite de `make` ne suffit pas à vérifier
qu’une annexe est effectivement incluse.
