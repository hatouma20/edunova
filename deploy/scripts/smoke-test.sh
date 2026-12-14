#!/usr/bin/env bash
# Démarre la pile de production sur un projet jetable, la vérifie, puis la supprime.
# Usage : bash deploy/scripts/smoke-test.sh   (KEEP=1 pour la laisser tourner)
set -euo pipefail
cd "$(dirname "$0")/../.."

export COMPOSE_PROJECT_NAME=edunova-smoke  # jamais le projet de production : ses volumes sont effacés
export DOMAIN=localhost HTTP_PORT=8080 HTTPS_PORT=8443 BACKUP_DIR=./.smoke/backups
export POSTGRES_PASSWORD="smoke$RANDOM$RANDOM" ENV_FILE=.smoke/env

mkdir -p "$BACKUP_DIR"
: > "$ENV_FILE"

# MSYS_NO_PATHCONV : sous Git Bash, ne pas réécrire les chemins destinés aux conteneurs.
compose() { MSYS_NO_PATHCONV=1 docker compose -f compose.prod.yaml --env-file "$ENV_FILE" "$@"; }
http=http://localhost:8080
https=https://localhost:8443
get() { curl -ks --max-time 15 "$@"; }
status() { get -o /dev/null -w '%{http_code}' "$@"; }
ok() { echo "ok : $1"; }
fail() { echo "ÉCHEC : $1" >&2; compose logs --tail 30 >&2 || true; exit 1; }
cleanup() {
  [ "${KEEP:-}" = 1 ] && return
  compose down -v --remove-orphans > /dev/null 2>&1 || true
  rm -rf .smoke
}
trap cleanup EXIT

compose up -d --build --wait --quiet-pull || fail "la pile ne démarre pas"
ok "les services sont sains"

[ "$(get -o /dev/null -w '%{http_code} %{redirect_url}' $http/my/courses)" = "301 https://localhost/my/courses" ] ||
  fail "HTTP ne redirige pas vers HTTPS"
ok "HTTP redirige vers HTTPS"

page=$(get $https/my/courses)
grep -q '<div id="app">' <<< "$page" || fail "l'application n'est pas servie sur une route interne"
asset=$(grep -o '/assets/[^"]*\.js' <<< "$page" | head -1)
for path in /my/courses "$asset"; do
  headers=$(get -D - -o /dev/null "$https$path")
  for header in strict-transport-security x-content-type-options x-frame-options content-security-policy; do
    grep -qi "^$header:" <<< "$headers" || fail "en-tête $header absent sur $path"
  done
done
grep -qi '^cache-control: max-age=31536000' <<< "$headers" || fail "les fichiers versionnés ne sont pas mis en cache"
ok "application, en-têtes de sécurité et cache"

[ "$(status $https/api/v1/health/ready)" = 200 ] || fail "l'API ou la base ne répond pas"
for path in /api/docs /api/openapi.json; do
  [ "$(status $https$path)" = 404 ] || fail "$path est exposé"
done
ok "API accessible, documentation masquée"

if get -o /dev/null https://127.0.0.1:8443/; then fail "un hôte inconnu est servi en HTTPS"; fi
if get -o /dev/null -H 'Host: autre.example' $http/; then fail "un hôte inconnu est servi en HTTP"; fi
ok "les autres noms d'hôte sont refusés"

exposed=$(compose ps --format '{{.Service}} {{.Ports}}' | grep -- '->' | awk '{print $1}' | tr '\n' ' ')
[ "$exposed" = "web " ] || fail "seul web doit publier des ports (trouvé : $exposed)"
ok "base et API non exposées"

register() { # $1 = numéro de compte ; en-têtes dans la sortie
  get -D - -o /dev/null -H 'Content-Type: application/json' -H "X-Forwarded-For: 203.0.113.$1" \
    -d "{\"role\":\"parent\",\"full_name\":\"Essai $1\",\"email\":\"essai$1@example.com\",\"password\":\"Essai-$POSTGRES_PASSWORD\"}" \
    $https/api/v1/auth/register
}
cookie=$(register 1 | grep -i '^set-cookie:') || fail "inscription refusée"
for flag in HttpOnly Secure SameSite=lax; do
  grep -qi "$flag" <<< "$cookie" || fail "le cookie de session n'est pas $flag"
done
ok "cookie de session protégé"

# 20 inscriptions par heure et par adresse : un X-Forwarded-For inventé ne doit pas y échapper.
for i in $(seq 2 20); do register "$i" > /dev/null; done
grep -q ' 429' <<< "$(register 21)" || fail "la limite d'inscriptions est contournable par X-Forwarded-For"
ok "limite par adresse non contournable"

users() { compose exec -T db psql -U edunova -d edunova -tAc 'select count(*) from users'; }
[ "$(users)" = 20 ] || fail "20 comptes attendus, $(users) trouvés"
compose exec -T backup sh /scripts/backup.sh > /dev/null || fail "la sauvegarde échoue"
dump=$(compose exec -T backup sh -c 'cd /backups && ls -1 edunova-*.dump | tail -n 1')
grep -q '20 compte' <<< "$(compose exec -T backup sh /scripts/verify-restore.sh)" ||
  fail "la sauvegarde ne se restaure pas"
ok "sauvegarde relue dans une base temporaire"

compose exec -T db psql -U edunova -d edunova -qc 'delete from users'
MSYS_NO_PATHCONV=1 CONFIRM=RESTAURER sh deploy/scripts/restore.sh "$dump" > /dev/null || fail "la restauration échoue"
[ "$(users)" = 20 ] || fail "les comptes ne sont pas revenus après restauration"
[ "$(status $https/api/v1/health/ready)" = 200 ] || fail "l'API ne repart pas après restauration"
ok "restauration complète après effacement"

# Un certificat obtenu après le démarrage doit remplacer le certificat provisoire.
subject() {
  compose exec -T web sh -c 'echo | openssl s_client -connect 127.0.0.1:443 -servername localhost 2>/dev/null | openssl x509 -noout -subject'
}
compose exec -T web openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj /CN=certificat-obtenu \
  -keyout /tmp/privkey.pem -out /tmp/fullchain.pem 2> /dev/null
compose cp web:/tmp/fullchain.pem .smoke/fullchain.pem > /dev/null
compose cp web:/tmp/privkey.pem .smoke/privkey.pem > /dev/null
compose exec -T certbot mkdir -p /etc/letsencrypt/live/localhost
compose cp .smoke/fullchain.pem certbot:/etc/letsencrypt/live/localhost/fullchain.pem > /dev/null
compose cp .smoke/privkey.pem certbot:/etc/letsencrypt/live/localhost/privkey.pem > /dev/null
compose exec -T web sh -c '/docker-entrypoint.d/40-certificates.sh && nginx -s reload'
sleep 2
grep -q certificat-obtenu <<< "$(subject)" || fail "le certificat obtenu n'est pas servi"
ok "bascule vers le certificat obtenu"

echo "Pile de production vérifiée."
