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

Les tests du backend créent et vident une base séparée `edunova_test` ; la base de développement
n'est pas touchée. Les parcours dans le navigateur ont été vérifiés à la demande, mais ne sont pas
encore automatisés (ni CI).
