#!/usr/bin/env bash
# Vérifie la variante « derrière un proxy » : un vrai Caddy devant la pile, sur un projet jetable.
# Usage : bash deploy/scripts/smoke-proxy.sh   (port 8443 libre)
set -Eeuo pipefail
cd "$(dirname "$0")/../.."

export COMPOSE_PROJECT_NAME=edunova-smoke-proxy EDGE_NETWORK=edunova-smoke-edge
export DOMAIN=localhost BACKUP_DIR=./.smoke/backups ENV_FILE=.smoke/env
export POSTGRES_PASSWORD="smoke$RANDOM$RANDOM"
proxy=edunova-smoke-caddy
other_network=edunova-smoke-other # celui de « l'autre projet »

mkdir -p "$BACKUP_DIR"
: > "$ENV_FILE"

compose() { MSYS_NO_PATHCONV=1 docker compose -f compose.prod.yaml -f compose.proxy.yaml --env-file "$ENV_FILE" "$@"; }
https=https://localhost:8443
anonymous() { curl -ks --max-time 15 "$@"; }
get() { anonymous -u "$access" "$@"; }
status() { anonymous -o /dev/null -w '%{http_code}' "$@"; }
ok() { echo "ok : $1"; }
# En CI, l'annotation est lisible sans ouvrir les journaux.
report() { [ -z "${GITHUB_ACTIONS:-}" ] || echo "::error::$1"; }
trap 'report "commande en échec ligne $LINENO"' ERR
fail() { report "ÉCHEC : $1"; echo "ÉCHEC : $1" >&2; compose logs --tail 30 >&2 || true; docker logs --tail 30 $proxy >&2 || true; exit 1; }
cleanup() {
  docker rm -f $proxy > /dev/null 2>&1 || true
  compose down -v --remove-orphans > /dev/null 2>&1 || true
  docker network rm $EDGE_NETWORK $other_network > /dev/null 2>&1 || true
  rm -rf .smoke
}
trap cleanup EXIT

docker network create $EDGE_NETWORK > /dev/null
compose up -d --build --wait --quiet-pull || fail "la pile ne démarre pas"
ok "les services sont sains"

[ -z "$(compose ps --format '{{.Ports}}' | grep -- '->' || true)" ] || fail "un port est publié sur le serveur"
[ -z "$(compose ps --services | grep certbot || true)" ] || fail "certbot ne doit pas tourner derrière un proxy"
ok "aucun port publié, pas de second certificat"

# Un Caddy déjà en service avec le site d'un autre projet, comme sur le serveur.
printf 'http://:81 {\n\trespond "autre projet"\n}\n' > .smoke/Caddyfile
# Le conteneur lit une copie : c'est ce qui arrive quand le fichier du serveur a été remplacé après le
# démarrage. Le script doit donc charger le fichier du disque, pas celui que voit le conteneur.
cp .smoke/Caddyfile .smoke/vu-par-caddy
# Sur son propre réseau, comme un projet Compose : sur le réseau par défaut, Docker change le serveur
# DNS du conteneur au raccordement, et Caddy garde l'ancien quelques secondes (502).
docker network create $other_network > /dev/null
here=$(pwd -W 2> /dev/null || pwd)
MSYS_NO_PATHCONV=1 docker run -d --name $proxy --network $other_network -p 127.0.0.1:8443:443 -p 127.0.0.1:8081:81 \
  -v "$here/.smoke/vu-par-caddy:/etc/caddy/Caddyfile:ro" caddy:2.10-alpine > /dev/null
other() { [ "$(anonymous --retry 10 --retry-delay 1 --retry-all-errors http://localhost:8081/)" = "autre projet" ]; }
other || fail "le Caddy de départ ne répond pas"

attach() {
  CADDY=$proxy NETWORK=$EDGE_NETWORK CADDYFILE=.smoke/Caddyfile ACCESS_FILE=.smoke/acces.txt \
    bash deploy/scripts/attach-caddy.sh > /dev/null
}
cp .smoke/Caddyfile .smoke/avant
if DOMAIN='{' attach 2> /dev/null; then fail "une configuration invalide est acceptée"; fi
cmp -s .smoke/avant .smoke/Caddyfile || fail "après un échec, l'ancienne configuration n'est pas remise"
other || fail "un échec a coupé le site de l'autre projet"
ok "configuration refusée : retour à l'ancienne"
attach || fail "le rattachement à Caddy échoue"
other || fail "le site de l'autre projet ne répond plus"
attach && [ "$(grep -c '# >>> EduNova' .smoke/Caddyfile)" = 1 ] || fail "le relancer duplique le site"
access="essai:$(sed -n 's/^Mot de passe : //p' .smoke/acces.txt)"
anonymous -o /dev/null --retry 20 --retry-delay 1 --retry-all-errors $https/ || fail "Caddy ne répond pas en HTTPS"
ok "site ajouté à un Caddy en service, l'autre site continue de répondre"

[ "$(status $https/)" = 401 ] || fail "le site s'ouvre sans mot de passe"
[ "$(status $https/api/v1/health/ready)" = 401 ] || fail "l'API répond sans mot de passe"
[ "$(status -u essai:faux $https/)" = 401 ] || fail "un mauvais mot de passe est accepté"
ok "accès protégé par mot de passe"

page=$(get -D - $https/my/courses)
# Le code HTTP et la dernière erreur de Caddy, pour comprendre un échec qui ne se reproduit pas ici.
reason() { echo "$(head -n 1 <<< "$page" | tr -d '\r') | $(docker logs $proxy 2>&1 | grep '"level":"error"' | tail -n 1 | cut -c 1-400 || true)"; }
grep -q '<div id="app">' <<< "$page" || fail "l'application n'est pas servie : $(reason)"
for header in strict-transport-security content-security-policy x-content-type-options x-robots-tag; do
  grep -qi "^$header:" <<< "$page" || fail "en-tête $header absent"
done
[ "$(get -o /dev/null -w '%{http_code}' $https/api/v1/health/ready)" = 200 ] || fail "l'API ou la base ne répond pas"
ok "application et API servies, en-têtes présents"

register() {
  get -D - -o /dev/null -H 'Content-Type: application/json' -H "X-Forwarded-For: 203.0.113.$1" \
    -d "{\"role\":\"parent\",\"full_name\":\"Essai $1\",\"email\":\"essai$1@example.com\",\"password\":\"Essai-$POSTGRES_PASSWORD\"}" \
    $https/api/v1/auth/register
}
cookie=$(register 1 | grep -i '^set-cookie:') || fail "inscription refusée"
grep -qi 'secure' <<< "$cookie" || fail "le cookie de session n'est pas Secure"
for i in $(seq 2 20); do register "$i" > /dev/null; done
grep -q ' 429' <<< "$(register 21)" || fail "la limite d'inscriptions est contournable par X-Forwarded-For"
ok "cookie protégé et limite non contournable"

# Sans cela, tous les visiteurs auraient l'adresse de Caddy et partageraient les mêmes limites.
caddy_ip=$(docker inspect $proxy --format "{{(index .NetworkSettings.Networks \"$EDGE_NETWORK\").IPAddress}}")
[ -n "$caddy_ip" ] || fail "adresse de Caddy introuvable"
seen=$(compose logs backend | grep 'POST /api/v1/auth/register' || true)
[ -n "$seen" ] || fail "aucune inscription dans les journaux de l'API"
grep -qF " $caddy_ip:" <<< "$seen" && fail "l'API voit l'adresse de Caddy au lieu de celle du visiteur"
ok "l'API reçoit l'adresse du visiteur"

echo "Variante derrière proxy vérifiée."
