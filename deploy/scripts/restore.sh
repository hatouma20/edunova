#!/bin/sh
# Remplace la base de production par une sauvegarde. DESTRUCTIF.
# Une copie de l'état actuel est faite avant. Usage : sh deploy/scripts/restore.sh <fichier.dump>
set -eu
cd "$(dirname "$0")/../.."
dump=${1:?usage : restore.sh <fichier.dump du dossier des sauvegardes>}

compose() { docker compose -f compose.prod.yaml --env-file "${ENV_FILE:-.env.prod}" "$@"; }

compose exec -T backup pg_restore --list "/backups/$dump" > /dev/null ||
  { echo "Sauvegarde introuvable ou illisible : $dump" >&2; exit 1; }

if [ "${CONFIRM:-}" != RESTAURER ]; then
  printf 'La base actuelle sera remplacée par %s. Tapez RESTAURER : ' "$dump"
  read -r CONFIRM
fi
[ "$CONFIRM" = RESTAURER ] || { echo "Annulé." >&2; exit 1; }

compose stop backend
compose exec -T backup sh /scripts/backup.sh avant-restauration
compose exec -T backup sh /scripts/apply-restore.sh "/backups/$dump"
# Sans recréer le conteneur : il garde les fichiers Compose facultatifs avec lesquels il a été lancé.
compose up -d --no-recreate --wait backend
echo "Base restaurée depuis $dump."
