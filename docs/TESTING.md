# Tests

Backend (dans le conteneur, services démarrés) :

```bash
docker compose exec -T backend pytest -p no:cacheprovider
```

Lint et types du backend, sur le poste :

```bash
cd backend && python -m venv .venv
.venv/Scripts/python -m pip install -e ".[dev]" -c requirements.lock
.venv/Scripts/python -m ruff check . && .venv/Scripts/python -m mypy
```

Sous Windows, le contrôle d'application peut bloquer des bibliothèques compilées du venv : exécuter
alors les tests dans le conteneur.

Frontend : `cd frontend && npm test && npm run typecheck && npm run lint && npm run build`

Pile de production (projet Docker jetable `edunova-smoke`, ports 8080 et 8443 libres) :
`bash deploy/scripts/smoke-test.sh`. Elle vérifie HTTPS, les en-têtes, l'exposition des services, l'envoi d'un
PDF, la sauvegarde et la restauration, puis efface tout ce qu'elle a créé.

Les tests du backend créent et vident une base séparée `edunova_test` ; la base de développement
n'est pas touchée. La CI (`.github/workflows/ci.yml`) lance ces trois
vérifications. Les parcours dans le navigateur ne sont pas encore automatisés.
