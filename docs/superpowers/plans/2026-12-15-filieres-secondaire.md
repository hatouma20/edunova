# Filières du secondaire — plan d'implémentation

> **Pour l'exécutant :** exécution en ligne (règle du projet : pas de subagents), tâche par tâche.

**Objectif :** distinguer les filières de la 2ᵉ secondaire au bac (programme par filière, cours rattachables à une filière).

**Architecture :** une nouvelle famille du catalogue (`tracks`), une table de correspondance niveau → filières et filière → matières, une colonne facultative `courses.track` (NULL = toutes les filières). Le tronc commun (`PROGRAM`) et les cours de départ ne changent pas.

**Stack :** FastAPI, SQLAlchemy, Alembic, Vue 3, vue-i18n, Vitest, pytest (dans le conteneur).

**Spec :** conversation du 2026-12-15 (conception approuvée par l'utilisateur) ; pas d'autre document.

## Contraintes globales
- Textes en arabe, français, anglais ; l'arabe se lit de droite à gauche, calculs isolés (`isolateMath`).
- Filières : s2 = `letters`, `sciences`, `services`, `it_tech` ; s3 et s4 = `letters`, `mathematics`, `experimental`, `economy`, `technical`, `computing`. Sport exclu.
- Listes de matières à faire relire contre les programmes officiels (mention dans `data.py`).
- Ne rien déployer. `compose.yaml` hors des commits.

## Points d'attention (tests)
- Une filière absente du niveau (ex. `mathematics` en `s2`) est refusée à la création du cours : 422.
- `track` omis ou `null` reste accepté et les cours existants ne changent pas.
- Vue d'une filière : cours sans filière + cours de cette filière, jamais ceux d'une autre.
- Filière inconnue dans l'URL de la page niveau : 404.
- Un niveau sans filière (ex. `b9`) refuse `?track=` : 404.

---

### Tâche 1 : catalogue et programme par filière (backend)

**Fichiers :** modifier `backend/app/modules/catalog/data.py`, `backend/app/modules/catalog/router.py` ; tester dans `backend/tests/test_catalog_tracks.py` (nouveau).

**Interfaces :**
- Produit : `TRACKS: list[dict]` (`item(code, ar, fr, en)`), `LEVEL_TRACKS: dict[str, list[str]]`, `TRACK_PROGRAM: dict[str, list[str]]` ; `CATALOG["tracks"]` ; `CODES["tracks"]` ; `GET /catalog/levels/{code}?track=<code>` renvoie `{"subjects": [...], "tracks": [codes du niveau]}` (sans `track` : tronc commun comme avant, plus la clé `tracks`).

- [ ] **Étape 1 : tests en échec** — `test_every_track_belongs_to_a_level_and_uses_known_subjects` (chaque filière de `LEVEL_TRACKS` est dans `CODES["tracks"]`, chaque matière de `TRACK_PROGRAM` dans `CODES["subjects"]`) ; `test_the_catalog_lists_tracks` ; `test_a_track_page_has_its_own_subjects` (`/catalog/levels/s3?track=letters` contient `philosophy`, pas `life_sciences`) ; `test_unknown_track_or_level_without_tracks_is_404` (`s3?track=nope`, `b9?track=letters`).
- [ ] **Étape 2 : lancer** `docker compose run --rm api pytest tests/test_catalog_tracks.py` → échec.
- [ ] **Étape 3 : implémenter** les structures dans `data.py` (voir listes ci-dessous), `CATALOG["tracks"]`, et le paramètre `track: str | None = None` du routeur : 404 si la filière n'est pas dans `LEVEL_TRACKS.get(code, [])` ; avec filière, `wanted = TRACK_PROGRAM[track]`, ordre = cette liste.
- [ ] **Étape 4 : lancer** les tests du catalogue → succès.
- [ ] **Étape 5 : commit** `feat(catalogue): filières du secondaire`.

Matières par filière : `letters` arabic, french, english, philosophy, history_geography, islamic_education, computer_science ; `sciences` arabic, french, english, math, physics, life_sciences, computer_science, technology, history_geography, islamic_education ; `services` arabic, french, english, math, economics, management, computer_science, history_geography, islamic_education ; `it_tech` arabic, french, english, math, physics, computer_science, technology, history_geography, islamic_education ; `mathematics` arabic, french, english, math, physics, life_sciences, philosophy, computer_science, history_geography, islamic_education ; `experimental` idem avec `life_sciences` avant `philosophy` ; `economy` arabic, french, english, math, economics, management, philosophy, computer_science, history_geography, islamic_education ; `technical` arabic, french, english, math, physics, technology, philosophy, computer_science, history_geography, islamic_education ; `computing` arabic, french, english, math, physics, computer_science, philosophy, history_geography, islamic_education.

### Tâche 2 : filière sur les cours (backend)

**Fichiers :** créer `backend/migrations/versions/0013_course_track.py` ; modifier `courses/models.py`, `courses/schemas.py`, `courses/service.py`, `courses/router.py` ; tester dans `backend/tests/test_course_tracks.py` (nouveau).

**Interfaces :**
- Consomme : `LEVEL_TRACKS`, `CODES["tracks"]`.
- Produit : `Course.track: Mapped[str | None]` (`String(16)`, nullable) ; `CourseIn.track: str | None = None` validé (connu et propre au niveau, sinon 422) ; `CourseOut.track: str | None` ; `GET /courses?track=` renvoie les cours sans filière et ceux de cette filière ; `GET /catalog/levels/{code}?track=` : le front filtre via `/courses?level=&track=`.

- [ ] **Étape 1 : tests en échec** — création avec `track="letters"` en `s3` → 201 et `track` renvoyé ; `track="mathematics"` en `s2` → 422 ; `track="letters"` en `b7` → 422 ; sans `track` → `null` ; modification d'un cours pour changer de filière ; `GET /courses?level=s3&track=letters` renvoie cours sans filière + `letters`, pas `technical`.
- [ ] **Étape 2 : lancer** → échec.
- [ ] **Étape 3 : implémenter** migration (colonne nullable, `downgrade` la retire), modèle, schémas (`model_validator` sur `CourseIn` pour la cohérence niveau/filière), `courses_out`, filtre `or_(Course.track.is_(None), Course.track == track)`.
- [ ] **Étape 4 : suite backend complète** (`pytest`, `ruff check`, `mypy`) → succès.
- [ ] **Étape 5 : commit** `feat(cours): filière facultative sur un cours`.

### Tâche 3 : interface (frontend)

**Fichiers :** modifier `frontend/src/api/types.ts`, `stores/catalog.ts` (famille `tracks`), `features/levels/LevelView.vue` (onglets), `features/courses/CatalogueView.vue` (filtre), `features/courses/CourseForm.vue` (liste facultative selon le niveau), `i18n/{ar,fr,en}.json` ; tests dans `features/tracks.spec.ts` (nouveau).

**Interfaces :** consomme `GET /catalog`, `GET /catalog/levels/{code}?track=`, `GET /courses?level=&track=`, champ `track` des cours.

- [ ] **Étape 1 : tests en échec** — page `/levels/s3` : onglets « Tronc commun » + 6 filières ; clic sur une filière → appel avec `?track=` ; page `/levels/b9` : pas d'onglets ; `CourseForm` en `s3` propose les filières, en `b7` non.
- [ ] **Étape 2 : lancer** `npx vitest run` (depuis `C:/...`) → échec.
- [ ] **Étape 3 : implémenter** ; la filière choisie vit dans la query `?track=` de la page niveau.
- [ ] **Étape 4 : `vitest`, `vue-tsc --noEmit`, `eslint src`** → succès.
- [ ] **Étape 5 : commit** `feat(niveaux): filières du secondaire`.

### Tâche 4 : vérification et clôture

- [ ] Navigateur, arabe 390 px puis français : `/levels/s3` onglets, filtre du catalogue, création d'un cours avec filière.
- [ ] Pile de production si le temps le permet (`docs/TESTING.md`).
- [ ] Mettre à jour `docs/EDUNOVA_PROGRESS.md`, fusionner dans `main`, pousser (après contrôle des secrets). Serveur non touché.
