# Déploiement en production

**Jamais exécuté sur un VPS réel à ce jour.** La pile a été vérifiée sur un poste de développement avec
`deploy/scripts/smoke-test.sh` ; l'obtention d'un certificat Let's Encrypt n'a pas pu être testée.
Avant d'accueillir de vrais élèves, lire les limites de [SECURITY.md](SECURITY.md), dont le point
juridique sur les mineurs.

## Ce qui tourne
| Service | Rôle |
|---|---|
| `web` | Nginx : HTTPS, application, relais de `/api/`. Seul service exposé (ports 80 et 443). |
| `backend` | API, sur un réseau interne sans accès à Internet. Applique les migrations au démarrage. |
| `db` | PostgreSQL 16, sur un réseau interne. |
| `backup` | `pg_dump` au démarrage puis chaque jour, dans `./backups`. |
| `certbot` | Renouvelle le certificat. |

## Prérequis
- VPS Ubuntu (4 vCPU, 8 Go) avec Docker Engine et le greffon Compose.
- Un nom de domaine avec un enregistrement `A` vers le serveur. Ne pas publier d'`AAAA` : sans IPv6
  activé dans Docker, tous les clients IPv6 auraient la même adresse pour les limites de débit.
- Ports 80 et 443 ouverts, et SSH restreint.

## Première installation
```bash
git clone https://github.com/hatouma20/edunova.git /opt/edunova && cd /opt/edunova
cp .env.prod.example .env.prod && chmod 600 .env.prod
# Renseigner DOMAIN et POSTGRES_PASSWORD (openssl rand -hex 24)
alias dc='docker compose -f compose.prod.yaml --env-file .env.prod'
dc up -d --build --wait
sh deploy/scripts/init-https.sh <e-mail-de-contact>
dc exec backend python -m app.cli create-admin <email> "<nom>"
```
Avant `init-https.sh`, le site répond avec un certificat auto-signé provisoire.

## Sauvegardes
- Fichiers dans `./backups`, lisibles par `root` seul, conservés 14 jours (`BACKUP_RETENTION_DAYS`).
- `dc ps` montre `backup` en mauvaise santé sans sauvegarde depuis 26 heures. Aucune alerte n'est
  envoyée : à consulter.
- Sauvegarde immédiate : `dc exec backup sh /scripts/backup.sh`
- Les PDF des leçons sont dans la base : chaque sauvegarde les recopie. Surveiller l'espace disque
  (jusqu'à 100 Mo par enseignant, multipliés par 14 jours de conservation).
- Vérifier la dernière, sans toucher à la base : `dc exec backup sh /scripts/verify-restore.sh`

**Une copie hors du serveur est indispensable et n'est pas automatisée.** Depuis une autre machine :

```bash
rsync -av --rsync-path="sudo rsync" <utilisateur>@<serveur>:/opt/edunova/backups/ ./edunova-backups/
```
Ces fichiers contiennent des données personnelles, dont celles d'enfants : les stocker chiffrés.

### Restaurer (remplace la base)
```bash
sh deploy/scripts/restore.sh edunova-AAAAMMJJTHHMMSSZ.dump
```
Le script demande confirmation, arrête l'API, sauvegarde l'état actuel
(`avant-restauration-….dump`), restaure à côté puis remplace la base.

## Mise à jour
```bash
dc exec backup sh /scripts/backup.sh avant-maj
git pull
dc up -d --build --wait
```
Quelques secondes d'interruption sont à prévoir. Pour revenir en arrière : revenir au commit précédent ;
si une migration a été appliquée, restaurer aussi la sauvegarde `avant-maj` (les données saisies depuis
sont perdues).

## Non couvert
Supervision et alertes, copie automatique hors serveur, envoi d'e-mails, mise à jour sans interruption.
