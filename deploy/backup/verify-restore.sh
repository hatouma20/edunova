#!/bin/sh
# Restaure une sauvegarde (la dernière par défaut) dans une base temporaire, puis la supprime.
# La base en service n'est pas touchée.
set -eu
dump=${1:-$(ls -1 /backups/edunova-*.dump | tail -n 1)}
check=edunova_restore_check

dropdb --if-exists "$check"
createdb "$check"
trap 'dropdb --if-exists "$check"' EXIT
pg_restore --exit-on-error --no-owner --dbname="$check" "$dump"

version=$(psql -d "$check" -tAc 'select version_num from alembic_version')
users=$(psql -d "$check" -tAc 'select count(*) from users')
echo "$dump : schéma $version, $users compte(s)"
