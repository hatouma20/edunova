#!/usr/bin/env bash
# Démarre la pile de production sur un projet jetable, la vérifie, puis la supprime.
# Usage : bash deploy/scripts/smoke-test.sh   (KEEP=1 pour la laisser tourner)
set -euo pipefail
cd "$(dirname "$0")/../.."

export COMPOSE_PROJECT_NAME=edunova-smoke  # jamais le projet de production : ses volumes sont effacés
export DOMAIN=localhost HTTP_PORT=8080 HTTPS_PORT=8443 BACKUP_DIR=./.smoke/backups
export POSTGRES_PASSWORD="smoke$RANDOM$RANDOM" ENV_FILE=.smoke/env

mkdir -p "$BACKUP_DIR"
printf '%s\n' AI_URL=http://fake-model:8080 SMTP_HOST=fake-mail SMTP_PORT=2525 SMTP_SECURITY=none \
  'SMTP_FROM=essai@example.com' > "$ENV_FILE"

# MSYS_NO_PATHCONV : sous Git Bash, ne pas réécrire les chemins destinés aux conteneurs.
compose() { MSYS_NO_PATHCONV=1 docker compose -f compose.prod.yaml -f compose.mail.yaml --env-file "$ENV_FILE" "$@"; }
http=http://localhost:8080
https=https://localhost:8443
get() { curl -ks --max-time 15 "$@"; }
status() { get -o /dev/null -w '%{http_code}' "$@"; }
ok() { echo "ok : $1"; }
fail() { echo "ÉCHEC : $1" >&2; compose logs --tail 30 >&2 || true; exit 1; }
cleanup() {
  [ "${KEEP:-}" = 1 ] && return
  docker rm -f edunova-smoke-model edunova-smoke-mail > /dev/null 2>&1 || true
  compose down -v --remove-orphans > /dev/null 2>&1 || true
  rm -rf .smoke
}
trap cleanup EXIT

compose up -d --build --wait --quiet-pull || fail "la pile ne démarre pas"
ok "les services sont sains"

# La sauvegarde faite au premier démarrage, avant toute action, doit déjà contenir le schéma.
compose exec -T backup sh /scripts/verify-restore.sh > /dev/null 2>&1 ||
  fail "la sauvegarde faite au démarrage est inutilisable"
ok "première sauvegarde exploitable"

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
# Le programme par niveau vient des cours livrés dans l'image.
grep -q '"outline":\[{"title"' <<< "$(get $https/api/v1/catalog/levels/s4)" || fail "le programme d'un niveau est vide"
ok "programme par niveau servi"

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

# Un PDF de 2 Mo doit traverser Nginx ; le compte enseignant compte parmi les 20 inscriptions.
api() { get -c .smoke/jar -b .smoke/jar -H "X-CSRF-Token: ${csrf:-}" "$@"; }
json() { api -H 'Content-Type: application/json' "$@"; }
field() { grep -o "\"$1\":\"[^\"]*\"" | head -1 | cut -d'"' -f4; }
sql() { compose exec -T db psql -U edunova -d edunova -tAqc "$1"; }
csrf=$(json -d "{\"role\":\"teacher\",\"full_name\":\"Essai prof\",\"email\":\"prof@example.com\",\"password\":\"Essai-$POSTGRES_PASSWORD\"}" \
  $https/api/v1/auth/register | field csrf_token)
json -o /dev/null -X PUT -d '{"headline":"Essai","bio":"Essai","diplomas":"Essai","experience_years":1,"subjects":["math"],"levels":["b7"],"languages":["fr"],"price_millimes":0,"mode":"online"}' \
  $https/api/v1/teacher/profile
sql "update teacher_profiles set status = 'approved'"
course=$(json -d '{"title":"Essai","description":"","subject":"math","level":"b7","language":"fr"}' \
  $https/api/v1/teacher/courses | field id)
lesson=$(json -d '{"title":"Essai","content":"Essai"}' $https/api/v1/teacher/courses/$course/lessons | field id)
{ printf '%%PDF-1.7\n'; head -c 2000000 /dev/urandom; } > .smoke/fiche.pdf
send() { api -H 'Content-Type: application/pdf' --data-binary "@$1" \
  "$https/api/v1/teacher/lessons/$lesson/attachments?filename=fiche.pdf" "${@:2}"; }
attachment=$(send .smoke/fiche.pdf | field id)
[ -n "$attachment" ] || fail "l'envoi d'un PDF de 2 Mo est refusé"
download() { api -o .smoke/recu.pdf $https/api/v1/attachments/$attachment && cmp -s .smoke/fiche.pdf .smoke/recu.pdf; }
download || fail "le PDF téléchargé diffère de celui envoyé"
head -c 7000000 /dev/zero > .smoke/trop-gros.pdf
[ "$(send .smoke/trop-gros.pdf -o /dev/null -w '%{http_code}')" = 413 ] || fail "un fichier de 7 Mo est accepté"
ok "PDF envoyé, relu à l'identique, et trop gros refusé"

# Une photo de plus d'1 Mo doit aussi traverser Nginx ; l'API la réencode.
compose exec -T backend python -c 'import os, sys; from PIL import Image
Image.frombytes("RGB", (900, 900), os.urandom(900 * 900 * 3)).save(sys.stdout.buffer, "PNG")' > .smoke/photo.png
photo=$(api -H 'Content-Type: image/png' --data-binary @.smoke/photo.png \
  $https/api/v1/teacher/profile/photo | field photo_url)
[ -n "$photo" ] || fail "l'envoi d'une photo de 2 Mo est refusé"
shown() { [ "$(api -o /dev/null -w '%{http_code} %{content_type}' "$https$photo")" = "200 image/jpeg" ]; }
shown || fail "la photo n'est pas servie à son auteur"
[ "$(status "$https$photo")" = 404 ] || fail "une photo non validée est publique"
sql "update teacher_profiles set status = 'approved'"  # la photo remet le profil en validation
[ "$(status "$https$photo")" = 200 ] || fail "la photo validée n'est pas publique"
ok "photo envoyée, publique seulement après validation"

# Sur processeur, une génération dépasse la minute : un faux modèle répond après 70 secondes.
docker run -d --name edunova-smoke-model --network "${COMPOSE_PROJECT_NAME}_app" --network-alias fake-model \
  "${COMPOSE_PROJECT_NAME}-backend" python -c '
import json, time
from http.server import BaseHTTPRequestHandler, HTTPServer
question = {"fact": "", "prompt": "1 + 1 ?", "correct": "2", "wrong": ["3", "4"]}
body = json.dumps({"choices": [{"message": {"content": json.dumps({"questions": [question]})}}]}).encode()
class Model(BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        time.sleep(70)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body)
HTTPServer(("0.0.0.0", 8080), Model).serve_forever()
' > /dev/null
for i in $(seq 1 30); do
  compose exec -T backend python -c 'import socket; socket.create_connection(("fake-model", 8080), 2)' 2> /dev/null && break
  sleep 1
done
draft=$(json --max-time 150 -d '{"title":"Essai","content":"Une lecon assez longue pour etre envoyee."}' \
  $https/api/v1/teacher/courses/$course/quiz-draft)
grep -q '"questions"' <<< "$draft" || fail "une génération de plus d'une minute est coupée : $draft"
ok "génération lente menée à son terme"

# 20 inscriptions par heure et par adresse : un X-Forwarded-For inventé ne doit pas y échapper.
for i in $(seq 2 19); do register "$i" > /dev/null; done
grep -q ' 429' <<< "$(register 21)" || fail "la limite d'inscriptions est contournable par X-Forwarded-For"
ok "limite par adresse non contournable"

# Mot de passe oublié : un faux serveur d'e-mails reçoit le lien, qui sert ensuite pour de vrai.
docker run -d --name edunova-smoke-mail --network "${COMPOSE_PROJECT_NAME}_mail" --network-alias fake-mail \
  "${COMPOSE_PROJECT_NAME}-backend" python -u -c '
import email, socketserver
from email import policy
class Mail(socketserver.StreamRequestHandler):
    def say(self, line):
        self.wfile.write(line + b"\r\n")
    def handle(self):
        self.say(b"220 essai")
        while line := self.rfile.readline():
            if line.upper().startswith(b"DATA"):
                self.say(b"354 go")
                data = b""
                while (part := self.rfile.readline()) not in (b".\r\n", b""):
                    data += part
                print(email.message_from_bytes(data, policy=policy.default).get_content())
            self.say(b"221 bye" if line.upper().startswith(b"QUIT") else b"250 ok")
socketserver.ThreadingTCPServer(("0.0.0.0", 2525), Mail).serve_forever()
' > /dev/null
for i in $(seq 1 30); do
  compose exec -T backend python -c 'import socket; socket.create_connection(("fake-mail", 2525), 2)' 2> /dev/null && break
  sleep 1
done
post() { get -o /dev/null -w '%{http_code}' -H 'Content-Type: application/json' -d "$2" "$https/api/v1/auth/$1"; }
mailed() { # $1 = page du lien ; affiche le jeton du dernier message reçu
  for i in $(seq 1 30); do
    docker logs edunova-smoke-mail 2>&1 | grep -o "https://localhost/$1#token=[A-Za-z0-9_-]*" | tail -1 |
      cut -d= -f2 | grep . && return
    sleep 1
  done
  return 1
}
# L'adresse doit d'abord être confirmée par son titulaire, connecté.
rm -f .smoke/jar
csrf=$(json -d "{\"identifier\":\"essai2@example.com\",\"password\":\"Essai-$POSTGRES_PASSWORD\"}" \
  $https/api/v1/auth/login | field csrf_token)
json -o /dev/null -X POST $https/api/v1/auth/email/verification
token=$(mailed verify-email) || fail "aucun lien de confirmation reçu"
[ "$(json -o /dev/null -w '%{http_code}' -d "{\"token\":\"$token\"}" $https/api/v1/auth/email/verify)" = 204 ] ||
  fail "le lien de confirmation est refusé"
[ "$(post password-reset '{"email":"essai2@example.com"}')" = 202 ] || fail "la demande de lien est refusée"
token=$(mailed reset-password) || fail "aucun lien reçu par e-mail"
[ "$(post password-reset/confirm "{\"token\":\"$token\",\"new_password\":\"Nouveau-$POSTGRES_PASSWORD\"}")" = 204 ] ||
  fail "le lien reçu est refusé"
[ "$(post login "{\"identifier\":\"essai2@example.com\",\"password\":\"Nouveau-$POSTGRES_PASSWORD\"}")" = 200 ] ||
  fail "le nouveau mot de passe ne fonctionne pas"
ok "adresse confirmée, lien reçu par e-mail et mot de passe changé"
rm -f .smoke/jar
csrf=$(json -d "{\"identifier\":\"prof@example.com\",\"password\":\"Essai-$POSTGRES_PASSWORD\"}" \
  $https/api/v1/auth/login | field csrf_token)

users() { compose exec -T db psql -U edunova -d edunova -tAc 'select count(*) from users'; }
[ "$(users)" = 20 ] || fail "20 comptes attendus, $(users) trouvés"
compose exec -T backup sh /scripts/backup.sh > /dev/null || fail "la sauvegarde échoue"
dump=$(compose exec -T backup sh -c 'cd /backups && ls -1 edunova-*.dump | tail -n 1')
grep -q '20 compte' <<< "$(compose exec -T backup sh /scripts/verify-restore.sh)" ||
  fail "la sauvegarde ne se restaure pas"
# « La dernière » est la plus récente, quel que soit son préfixe.
compose exec -T backup sh /scripts/backup.sh avant-maj > /dev/null || fail "la sauvegarde échoue"
grep -q 'avant-maj' <<< "$(compose exec -T backup sh /scripts/verify-restore.sh)" ||
  fail "la vérification n'a pas pris la sauvegarde la plus récente"
ok "sauvegarde relue dans une base temporaire"

compose exec -T db psql -U edunova -d edunova -qc 'delete from users'
rm -f .smoke/recu.pdf
MSYS_NO_PATHCONV=1 CONFIRM=RESTAURER sh deploy/scripts/restore.sh "$dump" > /dev/null || fail "la restauration échoue"
[ "$(users)" = 20 ] || fail "les comptes ne sont pas revenus après restauration"
[ "$(status $https/api/v1/health/ready)" = 200 ] || fail "l'API ne repart pas après restauration"
grep -q true <<< "$(get $https/api/v1/auth/password-reset)" || fail "la restauration a perdu la configuration d'e-mail"
download || fail "le PDF n'est pas revenu après restauration"
shown || fail "la photo n'est pas revenue après restauration"
ok "restauration complète après effacement, fichiers compris"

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
