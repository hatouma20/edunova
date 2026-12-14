#!/bin/sh
# Une sauvegarde au démarrage, puis une par jour.
trap exit TERM INT
while :; do
  sh /scripts/backup.sh || echo "ÉCHEC de la sauvegarde" >&2
  sleep 86400 &
  wait $!
done
