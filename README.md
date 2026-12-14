# EduNova

Plateforme éducative SaaS pour les élèves, les enseignants et les parents : mise en relation et réservation de cours, apprentissage en ligne et assistance pédagogique par une IA exécutée localement.

## État du projet

Socle technique en place (API, base de données, interface FR/EN). **Aucune fonctionnalité métier n'est encore implémentée.**

## Démarrer

Voir [l'installation](docs/INSTALLATION.md), [l'architecture](docs/ARCHITECTURE.md) et [les tests](docs/TESTING.md).

## Cible technique

- Frontend : Vue 3, TypeScript, Vite, Tailwind CSS
- Backend : Python, FastAPI, SQLAlchemy, Alembic
- Base de données : PostgreSQL
- Déploiement : Docker Compose et Nginx sur un seul VPS Ubuntu, sans GPU
- IA : un seul modèle local, sans API externe
