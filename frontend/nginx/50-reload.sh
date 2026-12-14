#!/bin/sh
# Prend en compte les certificats renouvelés sans redémarrer le conteneur.
(while sleep 21600; do /docker-entrypoint.d/40-certificates.sh && nginx -s reload; done) &
