# Sécurité

## En place
- Mots de passe Argon2id (10 caractères minimum).
- Sessions côté serveur ; cookie `HttpOnly`, `SameSite=Lax`, `Secure` sauf en développement.
  Seule l'empreinte du jeton est stockée.
- Jeton CSRF exigé sur toute modification authentifiée.
- Rôle et propriété vérifiés par le serveur ; la ressource d'autrui répond 404.
- Limitation des tentatives de connexion et des inscriptions.
- Journal d'audit des actions sensibles. Secrets dans `.env`, hors de Git.
- Contenus affichés en texte brut ; liens vidéo en `https` uniquement.
- Fichiers joints : PDF uniquement (signature vérifiée), envoyés par l'auteur validé, taille et
  quota limités, noms nettoyés, lus avec les mêmes droits que la leçon et toujours en téléchargement.

- Examens : questions masquées avant le démarrage, temps contrôlé par le serveur, corrigé révélé
  après la date limite. Seuls les élèves inscrits composent.

- Production : HTTPS et en-têtes de sécurité (dont une CSP sans script externe), base et API non
  exposées, hôtes inconnus refusés, documentation de l'API masquée, adresse du client non falsifiable.

## Mineurs
- Un élève de moins de 18 ans est créé par son parent, sans e-mail.
- Il ne peut pas réserver ; les avis sont publiés sans nom d'auteur.

## Limites connues (à traiter avant la mise en ligne)
- La date de naissance et le lien de parenté sont déclaratifs, et aucun e-mail n'est vérifié.
- Aucune récupération de mot de passe pour un adulte.
- Les cours d'un enseignant validé sont publiés sans relecture par un administrateur.
- **Les PDF joints ne sont ni analysés par un antivirus ni relus** : la vérification de la signature
  n'empêche pas un PDF piégé ou inapproprié. Ajouter une analyse ou une relecture avant d'ouvrir aux
  enfants. Un administrateur ne peut pas retirer un fichier seul depuis l'interface.
- Compteurs de tentatives en mémoire : remis à zéro au redémarrage, un seul processus API.
- Sauvegardes non chiffrées sur le serveur et sans copie externe automatique.
- Pas de suppression ni d'export de compte par l'utilisateur.
- Les attestations de fin de cours ne prouvent pas un niveau : les quiz se refont sans limite et le
  corrigé est montré. Elles se présentent comme non officielles et n'ont pas de vérification publique.
- Examens sans anti-triche : rien n'empêche l'aide extérieure ni le partage des questions. La note
  d'une copie entièrement en QCM est visible dès la remise.
- Aucun audit de sécurité indépendant.

## Droit tunisien — à vérifier avec un juriste
La loi organique n° 2004-63 sur les données personnelles semble exiger, pour un enfant, le
consentement du tuteur **et l'autorisation du juge de la famille** (article 28, d'après une source de
presse : texte officiel non vérifié), et prévoit des sanctions pénales. Aucune conformité n'est
revendiquée. Consulter un juriste et l'INPDP avant d'ouvrir la plateforme à des mineurs.
