# EduNova

Plateforme éducative pour les élèves, les parents et les enseignants en Tunisie, en arabe, français et
anglais. Elle est **en développement : ne pas l'utiliser avec de vraies données**.

## Disponible
- Comptes élève, parent, enseignant, administrateur ; un mineur est inscrit par son parent.
- Confirmation de l'adresse e-mail et mot de passe oublié, facultatifs (désactivés sans serveur SMTP).
- Photo de profil des enseignants, visible après validation par un administrateur.
- Profils enseignants validés par un administrateur, recherche, créneaux, réservations, avis.
- Cours, leçons, quiz corrigés automatiquement, suivi de la progression.
- Attestations de fin de cours imprimables (non officielles), visibles par l'élève et ses parents.
- Points et badges calculés à partir du travail fait, sans classement entre élèves.
- Deux jeux d'entraînement : calcul mental et paires de calcul, scores gardés sur l'appareil.
- Assistant local facultatif : propose des questions de quiz à l'enseignant, qui les relit.
- Fichiers PDF joints aux leçons par les enseignants validés, réservés aux élèves inscrits.
- Bibliothèque publique : documents, livres (PDF) et liens vers des vidéos, publiés par l'administration ou
  les enseignants validés ; l'élève qui a choisi sa classe ne voit que les contenus de son niveau.
- Tableaux de bord par rôle ; l'élève cherche un enseignant par niveau, matière et prix.
- Devoirs et examens chronométrés : QCM corrigés par le code, réponses rédigées par l'enseignant,
  notes sur 20 visibles par l'élève et ses parents.
- Notifications internes, référentiel scolaire tunisien, affichage de droite à gauche.
- Page d'accueil et une page par niveau, de la 7e année de base au baccalauréat.
- 115 cours de départ couvrant les 18 matières ; de la 7e au bac, chaque matière du programme a au
  moins un cours, avec quiz et devoir : l'enseignant les ajoute en brouillon depuis la bibliothèque.

## Non disponible
Notifications par e-mail, paiements, vidéos hébergées, académies,
tuteur IA pour les élèves.

La configuration de production est prête mais n'a jamais été déployée sur un serveur.

## Documentation
[Installation](docs/INSTALLATION.md) · [Déploiement](docs/DEPLOYMENT.md) · [Architecture](docs/ARCHITECTURE.md) ·
[Base de données](docs/DATABASE.md) · [Sécurité](docs/SECURITY.md) · [Tests](docs/TESTING.md)
