#!/bin/sh
# Appelé par Jibri à la fin d'un enregistrement : envoie la vidéo à EduNova.
# Jibri passe en argument le dossier de l'enregistrement (son nom commence par celui de la salle).
# Variables (fichier d'environnement de Jibri) : EDUNOVA_URL (ex. https://edunova.exemple.tn)
# et RECORDING_TOKEN (le même jeton que celui du backend).
set -eu
dir="$1"
file=$(find "$dir" -maxdepth 1 -name '*.mp4' | head -n 1)
[ -n "$file" ] || exit 0
room=$(basename "$dir" | sed 's/_[A-Za-z0-9]*$//' | tr 'A-Z' 'a-z')
curl --fail --silent --show-error --max-time 900 \
  -X POST "$EDUNOVA_URL/api/v1/internal/recordings/$room" \
  -H "X-Recording-Token: $RECORDING_TOKEN" \
  -H "Content-Type: video/mp4" \
  --data-binary "@$file"
rm -rf "$dir"
