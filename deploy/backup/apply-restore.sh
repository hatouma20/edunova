#!/bin/sh
# Appelé par deploy/scripts/restore.sh, API arrêtée. La base actuelle n'est supprimée
# qu'une fois la sauvegarde entièrement restaurée à côté.
set -eu
dump=$1
new=edunova_restoring

dropdb --if-exists "$new"
createdb "$new"
pg_restore --exit-on-error --no-owner --dbname="$new" "$dump"
dropdb --force "$PGDATABASE"
psql -d postgres -v ON_ERROR_STOP=1 -qc "alter database $new rename to $PGDATABASE"
