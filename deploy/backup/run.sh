#!/bin/sh
# Une sauvegarde au démarrage, puis une par jour.
trap exit TERM INT
# Au premier démarrage, l'API crée les tables : sauvegarder avant donnerait un fichier vide.
until psql -tAc 'select version_num from alembic_version' > /dev/null 2>&1; do
  sleep 2 &
  wait $!
done
while :; do
  sh /scripts/backup.sh || echo "ÉCHEC de la sauvegarde" >&2
  sleep 86400 &
  wait $!
done
