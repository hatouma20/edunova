# Installation (développement)

Prérequis : Docker avec Compose, Node 24. Python 3.13 sur le poste est facultatif.

```bash
cp .env.example .env          # puis remplacer le mot de passe aux deux endroits
docker compose up -d --build --wait
cd frontend && npm ci && npm run dev
```

Si la construction échoue avec « additional privileges requested » ou « failed to execute bake »,
désactiver Bake : `COMPOSE_BAKE=false docker compose up -d --build --wait` (PowerShell :
`$env:COMPOSE_BAKE = "false"` avant la commande).

- Application : http://localhost:5173
- Documentation de l'API : http://localhost:8000/api/docs
- PostgreSQL : 127.0.0.1:5435

Arrêt : `docker compose stop`. Les données restent dans le volume `edunova_db_data`.

Sous Windows, le rechargement automatique du backend ne détecte pas toujours les changements :
`docker compose restart backend`.

## Premiers comptes

```bash
docker compose exec backend python -m app.cli create-admin <email> "<nom>"
# Après l'inscription d'un enseignant : ajouter les 68 cours de départ et leurs devoirs, en brouillon
docker compose exec backend python -m app.cli load-samples <email-enseignant>
```

Les cours de départ (`backend/app/samples/`, au moins cinq par niveau) sont des brouillons : un enseignant doit
les relire, vérifier leur place dans le programme et ajuster la date limite du devoir avant de les
publier. Le référentiel des niveaux et matières est aussi à vérifier contre les programmes officiels.

## Dépendances du backend
Les versions sont figées dans `backend/requirements.lock`. Pour les mettre à jour : supprimer le
fichier, reconstruire, puis le régénérer et relancer les tests.

```bash
docker compose build backend
docker compose run --rm --no-deps -T backend pip freeze --exclude edunova-backend > backend/requirements.lock
```
