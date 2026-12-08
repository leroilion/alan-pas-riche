---
description: Intégrer explicitement des propositions approuvées et recompiler.
agent: campagne
---

Intègre uniquement les propositions explicitement approuvées dans cette demande :
$ARGUMENTS

Si les éléments souhaités ne sont pas désignés, présente le diff et attends
une décision. Compare chaque fichier existant avec sa copie de départ dans
`base/`. S’il existe un conflit, arrête-toi avant d’appliquer les changements.
Ne copie ni les transcriptions, ni les captures brutes, ni les brouillons.
Vérifie le PDF et l’EPUB en suivant `ATELIER.md`, puis présente le diff final.
Ne crée ni commit ni push.
