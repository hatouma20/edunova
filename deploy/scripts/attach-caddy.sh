#!/usr/bin/env bash
# Ajoute le site EduNova à un Caddy déjà en service, sans l'interrompre. À lancer sur le serveur.
# Usage : sudo DOMAIN=edunova.exemple.tn CADDY=conteneur CADDYFILE=/chemin/Caddyfile \
#           bash deploy/scripts/attach-caddy.sh
set -euo pipefail
cd "$(dirname "$0")/../.."

: "${DOMAIN:?DOMAIN manquant}" "${CADDY:?CADDY manquant (nom du conteneur)}"
: "${CADDYFILE:?CADDYFILE manquant (fichier sur le serveur)}"
caddy=$CADDY
network=${NETWORK:-edge}
access=${ACCESS_FILE:-./acces.txt}
user=essai

fail() { echo "ÉCHEC : $1" >&2; exit 1; }
# MSYS_NO_PATHCONV : sous Git Bash, ne pas réécrire les chemins destinés au conteneur.
in_caddy() { MSYS_NO_PATHCONV=1 docker exec -i "$caddy" caddy "$@"; }
# Le fichier du serveur est passé tel quel : s'il a été remplacé depuis le démarrage, le conteneur en
# voit encore l'ancienne version. Il la relira au prochain redémarrage.
load() { in_caddy "$1" --config - --adapter caddyfile < "$CADDYFILE" > /dev/null 2>&1; }

if grep -qF '# >>> EduNova' "$CADDYFILE"; then
  echo "EduNova est déjà dans $CADDYFILE : rien à faire."
  exit 0
fi
docker network inspect "$network" > /dev/null 2>&1 || fail "réseau $network absent : démarrer EduNova d'abord"
load validate || fail "la configuration actuelle est invalide, rien n'a été changé"

umask 077
password=$(openssl rand -hex 12)
hash=$(echo "$password" | in_caddy hash-password | tr -d '\r')
printf 'Adresse : https://%s\nIdentifiant : %s\nMot de passe : %s\n' "$DOMAIN" "$user" "$password" > "$access"

backup=$CADDYFILE.avant-edunova
cp -p "$CADDYFILE" "$backup"
docker network connect "$network" "$caddy" 2> /dev/null || true # déjà relié

# Ajout en fin de fichier, jamais de remplacement : le conteneur monte ce fichier précis.
{
  printf '\n# >>> EduNova\n'
  sed -e "s#{\$EDUNOVA_DOMAIN}#$DOMAIN#" -e "s#{\$EDUNOVA_USER}#$user#" \
    -e "s#{\$EDUNOVA_PASSWORD_HASH}#$hash#" deploy/caddy/edunova.caddy
  printf '# <<< EduNova\n'
} >> "$CADDYFILE"

if ! { load validate && load reload; }; then
  cat "$backup" > "$CADDYFILE"
  fail "Caddy refuse la nouvelle configuration : l'ancienne a été remise"
fi

echo "EduNova est servi sur https://$DOMAIN"
echo "Identifiant et mot de passe : $access (lisible par son propriétaire seul)"
echo "Ancienne configuration : $backup"
