# Base de données

| Domaine | Tables |
|---|---|
| Comptes | `users`, `auth_sessions`, `password_resets`, `email_verifications`, `parent_links`, `audit_logs` |
| Enseignants | `teacher_profiles`, `teacher_photos` |
| Réservations | `teacher_slots`, `bookings`, `reviews` |
| Cours | `courses`, `lessons`, `questions`, `attachments`, `enrollments`, `lesson_results`, `certificates` |
| Évaluations | `assessments`, `submissions` |
| Divers | `notifications` |

Garanties portées par la base : deux créneaux actifs d'un enseignant ne se chevauchent pas
(contrainte d'exclusion, extension `btree_gist`) ; une seule réservation active par élève et par
créneau ; un seul avis par réservation. La capacité est protégée par verrou de ligne dans
`modules/booking/service.py`. Une seule copie par élève et par évaluation (clé primaire). L'API
refuse de supprimer un cours qui contient des copies.

Une attestation (`certificates`) copie le nom de l'élève, le titre du cours et le nom de
l'enseignant : elle reste inchangée si le cours est modifié ou supprimé, et disparaît avec le compte
de l'élève. Elle est délivrée quand tous les quiz du cours sont faits avec 50 % de moyenne.

Les PDF joints aux leçons sont stockés dans la base (`attachments`) : la sauvegarde habituelle les
inclut. Limites : 5 Mo par fichier, 3 fichiers par leçon, 100 Mo par enseignant.
Les photos d'enseignants (`teacher_photos`, une par enseignant, 512 × 512) y sont aussi.

Migrations : `backend/migrations/versions/`. Elles s'appliquent au démarrage en développement. Les
tests vérifient qu'elles sont réversibles et concordent avec les modèles. **Un retour en arrière
supprime des données : sauvegarder avant.**
