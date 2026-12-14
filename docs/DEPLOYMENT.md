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

Mot de passe oublié : l'administrateur en crée un temporaire dans « Utilisateurs ». Si c'est le sien
qui est perdu, le remplacer depuis le serveur (demandé deux fois, jamais affiché) :
`dc exec backend python -m app.cli reset-password <e-mail>`

## Derrière un Caddy déjà en service
Si un autre Caddy occupe déjà les ports 80 et 443, il assure HTTPS et EduNova ne publie aucun port
(`compose.proxy.yaml`). Le site est protégé par mot de passe et non indexé : ce montage convient à un
essai privé, pas à l'ouverture au public. Vérifié avec `deploy/scripts/smoke-proxy.sh`.

```bash
git clone https://github.com/hatouma20/edunova.git /opt/edunova && cd /opt/edunova
cp .env.prod.example .env.prod && chmod 600 .env.prod
# Renseigner DOMAIN et POSTGRES_PASSWORD (openssl rand -hex 24)
docker network create edge
alias dc='docker compose -f compose.prod.yaml -f compose.proxy.yaml --env-file .env.prod'
dc up -d --build --wait
DOMAIN=<domaine> CADDY=<conteneur-caddy> CADDYFILE=<chemin>/Caddyfile bash deploy/scripts/attach-caddy.sh
cat acces.txt   # adresse, identifiant et mot de passe de l'essai
```

Le script ajoute un bloc à la fin du Caddyfile, le valide et recharge Caddy sans le redémarrer ; en cas
de refus, il remet l'ancien fichier. Pour que le rattachement survive à une recréation du conteneur
Caddy, ajouter aussi au fichier Compose de l'autre projet :

```yaml
services:
  caddy:
    networks: [default, edge]
networks:
  edge:
    external: true
```
**Reporter ce changement et le bloc Caddy dans les sources de cet autre projet**, sinon son prochain
déploiement les efface.

Pour retirer EduNova : supprimer le bloc entre `# >>> EduNova` et `# <<< EduNova`, recharger Caddy,
puis `dc down` (les données restent dans le volume).

## Assistant local (facultatif)
Il propose à l'enseignant des questions de quiz à partir d'une leçon. Le modèle tourne sur le serveur
(llama.cpp, Qwen3 4B), sans accès à Internet et sans être exposé. Compter environ 2,5 Go de disque et
4 Go de mémoire ; une génération occupe 3 processeurs pendant plusieurs minutes.

Mesuré le 2026-12-14 sur un portable de développement (i5-8250U, 4 fils, sans carte graphique) :
chargement du modèle environ 2 minutes, 3,7 Go de mémoire, puis 80 à 90 secondes pour 4 questions en
français, arabe ou anglais. Non mesuré sur un serveur.

```bash
sh deploy/scripts/get-model.sh
printf 'COMPOSE_PROFILES=ai\nAI_URL=http://ai:8080\n' >> .env.prod
dc up -d --wait
```
Pour le retirer : supprimer ces deux lignes, puis `dc --profile ai rm -sf ai && dc up -d`.

## E-mails : mot de passe oublié (facultatif)
Sans configuration, la page de connexion invite à s'adresser à l'administrateur. Avec un serveur
SMTP (le vôtre ou celui d'un fournisseur), elle propose un lien à usage unique, valable 30 minutes. Il n'est envoyé qu'aux adresses confirmées :
un message part à l'inscription ; les comptes plus anciens le demandent depuis « Mon compte ».

Renseigner `SMTP_HOST`, `SMTP_FROM` et, selon le fournisseur, `SMTP_USER`, `SMTP_PASSWORD`,
`SMTP_PORT`, `SMTP_SECURITY` (`starttls` par défaut, ou `ssl`) dans `.env.prod`, puis ajouter
`-f compose.mail.yaml` à l'alias `dc` :
```bash
dc up -d --wait   # avec -f compose.mail.yaml
```
Ce fichier donne à l'API une sortie vers Internet, qu'elle n'a pas sinon. **L'oublier lors d'une mise
à jour désactive l'envoi.** Le domaine d'envoi doit publier SPF et DKIM chez le fournisseur, faute de
quoi les messages finissent en indésirables.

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
Derrière un Caddy, utiliser l'alias `dc` de la section correspondante.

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
