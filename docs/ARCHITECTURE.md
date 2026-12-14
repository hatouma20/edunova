# Architecture

Monolithe modulaire sur un seul VPS. Ce document distingue ce qui existe de ce qui est prévu.

## En place
- `backend/` : FastAPI. `app/core` (configuration, base, erreurs), `app/modules/<domaine>`.
- `frontend/` : Vue 3 et TypeScript. `layouts/`, `features/<domaine>`, `components/`, `i18n/`.
- PostgreSQL 16, source de vérité ; schéma géré par Alembic.
- `compose.yaml` : développement uniquement (`db`, `backend`). Le frontend tourne sur le poste.

## Conventions
- API sous `/api/v1` ; documentation OpenAPI sur `/api/docs`.
- Erreurs : `{"error": {"code": "...", "message": "..."}}`.
- Configuration par variables d'environnement, aucune adresse codée en dur.
- Un layout par portail, déclaré comme route parente dans `frontend/src/router.ts`.

## Décisions
- Pas d'organisations (écoles, centres) en V1 : enseignants indépendants (validé le 2026-12-14).
- Pas de Redis en V1 : sessions et file de tâches iront dans PostgreSQL.
- En production, Nginx servira le frontend compilé (pas de conteneur frontend).

## Prévu, non réalisé
Authentification et rôles, modules métier, worker, stockage de fichiers, IA locale (Ollama derrière
une interface interne), Nginx et HTTPS.
