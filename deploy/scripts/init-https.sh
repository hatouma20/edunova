#!/bin/sh
# Premier certificat Let's Encrypt. Le domaine doit déjà pointer vers ce serveur et le port 80
# être ouvert. Usage : sh deploy/scripts/init-https.sh <e-mail de contact>
set -eu
cd "$(dirname "$0")/../.."
email=${1:?usage : init-https.sh <e-mail de contact>}

compose() { docker compose -f compose.prod.yaml --env-file "${ENV_FILE:-.env.prod}" "$@"; }
domain=$(compose exec -T web printenv DOMAIN)

compose run --rm --entrypoint certbot certbot certonly --webroot -w /var/www/certbot \
  -d "$domain" --email "$email" --agree-tos --no-eff-email
compose exec -T web sh -c '/docker-entrypoint.d/40-certificates.sh && nginx -s reload'
echo "HTTPS actif pour $domain."
