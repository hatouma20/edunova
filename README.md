# EduNova

Plateforme éducative pour les élèves, les parents et les enseignants en Tunisie, en arabe, français et
anglais. Elle est **en développement : ne pas l'utiliser avec de vraies données**.

## Disponible
- Comptes élève, parent, enseignant, administrateur ; un mineur est inscrit par son parent.
- Mot de passe oublié par e-mail, facultatif (désactivé sans serveur SMTP).
- Photo de profil des enseignants, visible après validation par un administrateur.
- Profils enseignants validés par un administrateur, recherche, créneaux, réservations, avis.
- Cours, leçons, quiz corrigés automatiquement, suivi de la progression.
- Attestations de fin de cours imprimables (non officielles), visibles par l'élève et ses parents.
- Points et badges calculés à partir du travail fait, sans classement entre élèves.
- Deux jeux d'entraînement : calcul mental et paires de calcul, scores gardés sur l'appareil.
- Assistant local facultatif : propose des questions de quiz à l'enseignant, qui les relit.
- Fichiers PDF joints aux leçons par les enseignants validés, réservés aux élèves inscrits.
- Devoirs et examens chronométrés : QCM corrigés par le code, réponses rédigées par l'enseignant,
  notes sur 20 visibles par l'élève et ses parents.
- Notifications internes, référentiel scolaire tunisien, affichage de droite à gauche.
- 68 cours de départ couvrant les 18 matières et au moins cinq par niveau, avec quiz et devoir : l'enseignant les ajoute en
  brouillon depuis la bibliothèque.

## Non disponible
Vérification des adresses e-mail, notifications par e-mail, paiements, vidéos hébergées, académies,
tuteur IA pour les élèves.

La configuration de production est prête mais n'a jamais été déployée sur un serveur.

## Documentation
[Installation](docs/INSTALLATION.md) · [Déploiement](docs/DEPLOYMENT.md) · [Architecture](docs/ARCHITECTURE.md) ·
[Base de données](docs/DATABASE.md) · [Sécurité](docs/SECURITY.md) · [Tests](docs/TESTING.md)
