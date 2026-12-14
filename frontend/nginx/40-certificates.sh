#!/bin/sh
# Sert le certificat Let's Encrypt s'il existe, sinon un certificat auto-signé provisoire
# pour que Nginx puisse démarrer et répondre au défi de validation.
set -eu
: "${DOMAIN:?DOMAIN manquant}"
live=/etc/letsencrypt/live/$DOMAIN
tls=/etc/nginx/tls
mkdir -p "$tls"

if [ -f "$live/fullchain.pem" ]; then
  ln -sf "$live/fullchain.pem" "$tls/fullchain.pem"
  ln -sf "$live/privkey.pem" "$tls/privkey.pem"
elif [ ! -f "$tls/fullchain.pem" ]; then
  openssl req -x509 -newkey rsa:2048 -nodes -days 30 -subj "/CN=$DOMAIN" \
    -addext "subjectAltName=DNS:$DOMAIN" \
    -keyout "$tls/privkey.pem" -out "$tls/fullchain.pem" 2> /dev/null
  echo "Certificat auto-signé provisoire pour $DOMAIN"
fi
