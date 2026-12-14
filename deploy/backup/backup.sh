#!/bin/sh
# Usage : backup.sh [préfixe]. Les fichiers contiennent des données personnelles.
set -eu
umask 077
target=/backups/${1:-edunova}-$(date -u +%Y%m%dT%H%M%SZ).dump

pg_dump --format=custom --file="$target.part"
pg_restore --list "$target.part" > /dev/null  # archive lisible
mv "$target.part" "$target"

# Les anciennes ne sont supprimées qu'après une sauvegarde réussie.
find /backups -name '*.dump' -mtime +"${BACKUP_RETENTION_DAYS:-14}" -delete
echo "Sauvegarde : $target"
