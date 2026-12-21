# Séances en direct et enregistrement

## Fonctionnement
1. L'enseignant planifie une séance dans l'éditeur de son cours (« Séances en direct »).
   EduNova crée la salle (`MEETING_BASE_URL/EduNova-<hasard>`) et notifie tous les élèves inscrits
   (et leurs parents). Le lien s'ouvre dans le cours 30 minutes avant le début, jusqu'à la fin.
2. À la fin de la séance, l'enregistreur envoie la vidéo à
   `POST /api/v1/internal/recordings/<salle>` avec l'en-tête `X-Recording-Token`.
   La vidéo apparaît alors dans le cours (« Revoir l'enregistrement ») et les élèves sont prévenus.
3. Les vidéos sont dans le volume `recordings` (`/data/recordings`). Supprimer la séance supprime la vidéo.

## Réglages (.env.prod)
- `RECORDING_TOKEN` : long secret aléatoire (`openssl rand -hex 32`). Vide = réception fermée.
- `MEETING_BASE_URL` : adresse de votre Jitsi (par défaut `https://meet.jit.si`, qui n'enregistre pas).
- `JITSI_JWT_APP_ID` (défaut `edunova`) et `JITSI_JWT_SECRET` : authentification par jeton d'un Jitsi hébergé.
  Ils doivent être identiques à `JWT_APP_ID` / `JWT_APP_SECRET` de Jitsi. EduNova signe alors chaque lien
  de salle (`?jwt=…`, valable 8 h) : l'enseignant y est modérateur et seul à pouvoir enregistrer, personne
  d'autre ne peut créer de salle sur votre serveur. Sans secret, les liens restent ouverts.

## Enregistrement automatique (Jibri)
`deploy/visio/finalize.sh` est le script de fin d'enregistrement de Jibri (`finalize_recording_script_path`).
Jibri exige un Jitsi hébergé par vos soins (web, prosody, jicofo, jvb, jibri), le module noyau `snd-aloop`
et une machine capable d'encoder (≈ 2 cœurs et 2 à 3 Go par enregistrement simultané).
Ne rien installer sur le VPS partagé sans accord : voir la proposition de déploiement.

## Enregistrement démarré tout seul
Plus de bouton ni de lien à coller : `deploy/visio/auto-record.html` est monté dans le conteneur web de Jitsi
(`/usr/share/jitsi-meet/plugin.head.html`, lecture seule). Quand l'enseignant — modérateur grâce au jeton —
entre dans la salle, la page demande elle-même l'enregistrement à Jibri ; les élèves n'ont pas la main.
À la fin, `finalize.sh` envoie la vidéo à `POST /internal/recordings/{salle}` : EduNova la range dans la séance
de classe **ou** dans le créneau individuel dont la salle porte ce nom, et prévient les familles.
- Un seul enregistrement à la fois (un Jibri) ; si Jibri est occupé, la séance a lieu sans vidéo.
- Si la salle se vide puis se rouvre, le nouvel enregistrement remplace le précédent.
- L'enseignant peut supprimer la vidéo (séance de classe ou séance individuelle) ; il confirme avant.
- Les mineurs étant filmés, l'accord des familles est à recueillir en amont (voir docs/SECURITY.md).
- Salle externe (Zoom, Meet…) collée à la place de la salle automatique : pas d'enregistrement.

