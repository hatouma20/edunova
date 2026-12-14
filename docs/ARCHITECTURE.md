# Architecture

Monolithe modulaire destiné à un seul VPS.

## En place
- `backend/app/core` : configuration, base, erreurs, sécurité, limitation de débit.
- `backend/app/modules/` : `users`, `catalog`, `teachers`, `booking`, `courses`, `assessments`, `rewards`, `ai` (seul accès au modèle local),
  `notifications`, `health`.
- `frontend/src` : `features/<domaine>`, `components`, `stores` (Pinia), `lib`, `api`, `i18n`.
- PostgreSQL 16, source de vérité ; schéma géré par Alembic.
- `compose.yaml` : développement. Le frontend tourne sur le poste.
- `compose.prod.yaml` : production (Nginx avec HTTPS, API, base, sauvegardes, certbot). Voir
  [DEPLOYMENT.md](DEPLOYMENT.md).
- CI GitHub Actions : tests, lint, types et vérification de la pile de production.

## Conventions
- API sous `/api/v1`, documentée sur `/api/docs`.
- Erreurs : `{"error": {"code": "...", "message": "...", "fields": []}}` ; le frontend traduit `code`.
- Prix en millimes (entiers). Dates stockées en UTC, affichées à l'heure de Tunis.
- Traductions : `frontend/src/i18n/{ar,fr,en}.json`, mêmes clés (vérifié par un test).

- Calculs en arabe : isolés de gauche à droite à l'affichage (`isolateMath`), texte enregistré
  inchangé. Les champs de saisie ne sont pas concernés.

## Décisions
- Pas d'organisations (écoles, centres) en V1.
- Pas de Redis : sessions dans PostgreSQL. Le compteur de tentatives est en mémoire (un processus).
- Un seul layout avec une navigation propre à chaque rôle ; à scinder si les portails divergent.
- Référentiel scolaire dans le code (`modules/catalog/data.py`), pas en base.
- Correction des quiz et des QCM par le code, jamais par une IA.
- Devoirs et examens : le temps est arbitré par le serveur (30 s de marge réseau). Sans worker, une
  copie expirée est close à sa consultation suivante, avec les réponses enregistrées.

## Prévu, non réalisé
Worker, stockage de fichiers, IA locale (Ollama derrière une interface interne).
