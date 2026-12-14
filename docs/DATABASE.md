# Base de données

| Domaine | Tables |
|---|---|
| Comptes | `users`, `auth_sessions`, `parent_links`, `audit_logs` |
| Enseignants | `teacher_profiles` |
| Réservations | `teacher_slots`, `bookings`, `reviews` |
| Cours | `courses`, `lessons`, `questions`, `enrollments`, `lesson_results` |
| Évaluations | `assessments`, `submissions` |
| Divers | `notifications` |

Garanties portées par la base : deux créneaux actifs d'un enseignant ne se chevauchent pas
(contrainte d'exclusion, extension `btree_gist`) ; une seule réservation active par élève et par
créneau ; un seul avis par réservation. La capacité est protégée par verrou de ligne dans
`modules/booking/service.py`. Une seule copie par élève et par évaluation (clé primaire). L'API
refuse de supprimer un cours qui contient des copies.

Migrations : `backend/migrations/versions/`. Elles s'appliquent au démarrage en développement. Les
tests vérifient qu'elles sont réversibles et concordent avec les modèles. **Un retour en arrière
supprime des données : sauvegarder avant.**
