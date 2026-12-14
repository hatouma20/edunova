#!/bin/sh
# Télécharge le modèle local (Qwen3 4B, licence Apache 2.0, environ 2,5 Go) et vérifie son empreinte.
# Rien n'est envoyé : c'est un simple téléchargement. Usage : sh deploy/scripts/get-model.sh
set -eu
cd "$(dirname "$0")/../.."
file=models/Qwen3-4B-Q4_K_M.gguf
revision=bc640142c66e1fdd12af0bd68f40445458f3869b
sha256=7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5
mkdir -p models
check() { echo "$sha256  $file" | sha256sum -c - > /dev/null 2>&1; }
check && { echo "Modèle déjà présent et vérifié."; exit 0; }
curl -fL --retry 5 -C - -o "$file" \
  "https://huggingface.co/Qwen/Qwen3-4B-GGUF/resolve/$revision/Qwen3-4B-Q4_K_M.gguf"
check || { echo "Empreinte incorrecte : supprimer $file et recommencer." >&2; exit 1; }
echo "Modèle téléchargé et vérifié."
