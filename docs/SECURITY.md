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
- Photos d'enseignants : JPEG, PNG ou WebP de 5 Mo et 40 mégapixels au plus, toujours réencodées en
  carré JPEG (position GPS et autres métadonnées retirées). Chaque nouvelle photo remet le profil en
  validation ; avant cela, seuls l'enseignant et l'administrateur la voient. Aucune photo d'élève.
  L'administrateur doit refuser une photo montrant un mineur : aucun contrôle automatique.

- Examens : questions masquées avant le démarrage, temps contrôlé par le serveur, corrigé révélé
  après la date limite. Seuls les élèves inscrits composent.

- Production : HTTPS et en-têtes de sécurité (dont une CSP sans script externe), base et API non
  exposées, hôtes inconnus refusés, documentation de l'API masquée, adresse du client non falsifiable.

## Mot de passe oublié par e-mail (désactivé sans serveur SMTP)
- Même réponse qu'un compte existe ou non ; l'envoi a lieu après la réponse.
- Jeton à usage unique, 30 minutes, seule son empreinte est stockée ; placé après le `#` du lien, il
  n'entre dans aucun journal. L'adresse du lien vient de la configuration, jamais de la requête.
- Un nouveau lien ou tout changement de mot de passe annule le précédent ; les sessions sont fermées.
- 3 demandes par heure et par adresse e-mail, 10 par adresse IP.
- Exclus : les administrateurs (commande `reset-password`) et les enfants, qui n'ont pas d'e-mail.
- Le lien n'est envoyé qu'à une adresse **confirmée** : le titulaire, connecté, ouvre un lien reçu à
  cette adresse (24 heures). Recevoir le message ne suffit pas. Changer d'adresse demande le mot de
  passe et annule la confirmation.
- L'inscription reste possible sans confirmation : une personne peut donc occuper l'adresse d'une
  autre, sans pouvoir la faire confirmer.

## Assistant local
- Aucun service d'IA externe : le modèle tourne sur le serveur, sur un réseau sans Internet, joignable
  par la seule API. Seuls le titre et le texte de la leçon lui sont transmis, jamais les PDF ni des
  données d'élèves.
- Réservé à l'enseignant validé, sur son propre cours ; une génération à la fois.
- La sortie est revalidée comme une saisie et **n'est jamais enregistrée sans l'enseignant**. Un petit
  modèle se trompe : la relecture de chaque question et de sa réponse est indispensable.
- Essai du 2026-12-14 (une génération par langue, 12 questions) : aucune réponse marquée fausse, mais
  une question admettait plusieurs bonnes réponses et une autre tournait en rond ; plusieurs choix faux
  étaient trop évidents. Une première version du format donnait des réponses fausses : remesurer après
  tout changement de modèle ou de consigne.
- Garde-fous sur la sortie : chaque question doit citer une phrase retrouvée dans la leçon (au moins
  75 % de ses mots, voyelles brèves arabes et accents ignorés), sa bonne réponse doit venir de cette
  phrase sans figurer dans la question, et aucun choix faux ne doit être un morceau recopié de la
  phrase (mots et symboles dans le même ordre : « 1 + t » face à « 1 − t » reste un vrai choix faux)
  ni contenir toute la bonne réponse (« … + 0 »). Les questions écartées sont comptées et signalées à
  l'enseignant. Le juge ne comprend pas le sens : deux écritures équivalentes d'un même résultat lui
  échappent, la relecture reste indispensable.
- Devoirs : l'assistant propose aussi des questions de devoir (choix et questions ouvertes avec corrigé
  tiré du cours), jamais enregistrées sans l'enseignant. L'état « modèle prêt » est interrogé avant
  d'afficher le bouton (le chargement dure environ une minute).
- Plan de cours : l'enseignant décrit son cours (20 à 2 000 caractères) et l'assistant propose 1 à 5
  leçons. Contrairement au quiz, rien ne permet de vérifier les faits dans un texte : le brouillon est
  annoncé comme généré par une IA, relu et corrigé avant d'être ajouté, jamais enregistré seul. Seuls la
  description et le titre du cours sont transmis au modèle.
- Mesure : `python -m app.modules.ai.evaluation [nombre] [graine]` tire des leçons réelles, interroge le
  modèle et indique le taux de questions gardées (`EVAL_SHOW=1` affiche les écartées, `EVAL_DUMP` /
  `EVAL_REPLAY` rejouent un jugement sans modèle). Mesures du 2026-12-15 sur 9 leçons (graine 2),
  aucune génération en échec, environ une minute par génération : 22 questions gardées sur 28 avec un
  premier juge (qui écartait à tort des choix faux ne différant que par un signe), 25 sur 28 avec le
  juge actuel sur les mêmes sorties. Une consigne plus insistante sur des choix « très différents » a
  donné moins bien (22 sur 28 avec le juge actuel) et n'a pas été retenue. Remesurer après tout
  changement de modèle ou de consigne.
- Aucun élève ne dialogue avec le modèle.

## Import de documents (PDF, Word)
- L'enseignant propriétaire du cours envoie un PDF, un .docx ou un ancien .doc (30 Mo au plus) ; le
  serveur en tire du texte découpé en leçons proposées. Rien n'est enregistré avant la relecture.
- Le format est reconnu à l'**en-tête du fichier**, pas à son nom ni à son type annoncé. Taille bornée
  pendant la lecture du corps (et 31 Mo côté nginx pour cette seule route).
- PDF : texte lu par pdfium (300 pages au plus). .docx : seul `word/document.xml` est lu avec l'analyseur
  XML standard (la taille décompressée est bornée à 60 Mo contre les archives piégées). Aucun code, macro
  ni lien du document n'est exécuté ni suivi.
- Ancien .doc : lu par `antiword`, programme ancien écrit en C, donc le plus exposé : lancé sans shell,
  sur un fichier temporaire créé par le serveur, avec 20 s et 512 Mo de mémoire au plus, sous
  l'utilisateur non privilégié du conteneur. Si ce risque est jugé trop grand, retirer le paquet du
  Dockerfile : l'import répond alors « .doc non pris en charge » et reste ouvert au .docx et au PDF.
- Un PDF scanné n'a pas de texte : l'import le dit (aucune reconnaissance de caractères).
- Mode « fidèle » (défaut pour un PDF) : la page est dessinée par pdfium puis découpée en lignes ; le texte
  n'est gardé que pour une ligne sûre (gauche→droite, encre couverte par le texte, sans fraction, tableau
  ni image derrière), le reste devient des morceaux d'image ré-encodés (PNG gris ou JPEG), 200 au plus,
  60 pages au plus. Aucun modèle d'IA n'intervient, aucun code du PDF n'est exécuté.
- Images importées (PDF, .docx) : décodées puis ré-encodées en JPEG/PNG (rien du fichier d'origine
  n'est servi), au plus 30 par import, 1,5 Mo chacune, 40 Mo par cours ; seuls PNG/JPEG/GIF/BMP
  sont lus. Elles ne se lisent qu'avec le droit de lire le cours (`GET /courses/{id}/images/{id}`)
  et sont supprimées à l'import suivant si aucune leçon ne les cite.
- Texte des leçons : balisage simple (titres, gras, listes, tableaux, images) lu par `parseRich`,
  affiché par Vue sans `v-html` : aucun HTML saisi n'est interprété.
- Équations Word (OMML) : converties par `omml.py` en LaTeX à partir de formes connues seulement
  (texte échappé, `$` supprimé, taille et profondeur bornées) ; affichées par KaTeX en MathML avec
  `trust` désactivé (ni lien, ni HTML, ni image). La CSP (`default-src 'self'`) bloque les attributs
  `style` en ligne : seules les matrices et `aligned` en utilisent, leur alignement peut s'en ressentir.
- Fichier d'origine joint : PDF ou .docx sans macro (ni `vbaProject`, ni objet `.bin`) ; un .docx
  se télécharge, il ne s'affiche pas ; un ancien .doc (macros possibles) n'est jamais joint.

## Mineurs
- Un élève de moins de 18 ans est créé par son parent, sans e-mail.
- Il ne peut pas réserver ; les avis sont publiés sans nom d'auteur.
- Les séances en visio sont enregistrées automatiquement (voir docs/VISIO.md) : la vidéo n'est lisible que
  par l'enseignant, les inscrits au cours (ou la réservation confirmée) et leurs parents, jamais en accès
  public ; l'enseignant peut la supprimer. Recueillir l'accord des familles avant d'enregistrer des mineurs.

## Limites connues (à traiter avant la mise en ligne)
- La date de naissance et le lien de parenté sont déclaratifs, et aucun e-mail n'est vérifié.
- Mot de passe oublié : pas d'e-mail. L'administrateur crée un mot de passe temporaire (journalisé,
  sessions fermées) et doit vérifier lui-même l'identité du demandeur. Il pourrait entrer dans le
  compte avec ; la personne doit le remplacer avant de pouvoir faire quoi que ce soit.
- Les cours d'un enseignant validé sont publiés sans relecture préalable. Un élève inscrit peut
  signaler une leçon ; l'administrateur classe ou retire le cours. Personne n'est prévenu hors de
  l'application : consulter les signalements régulièrement. Les profils, les avis et les devoirs ne se
  signalent pas.
- **Les PDF joints ne sont ni analysés par un antivirus ni relus** : la vérification de la signature
  n'empêche pas un PDF piégé ou inapproprié. Ajouter une analyse ou une relecture avant d'ouvrir aux
  enfants. Un administrateur ne peut pas retirer un fichier seul depuis l'interface.
- Compteurs de tentatives en mémoire : remis à zéro au redémarrage, un seul processus API.
- Sauvegardes non chiffrées sur le serveur et sans copie externe automatique.
- Le fichier « mes données » n'est pas chiffré : il est ensuite sous la seule responsabilité de la
  personne.
- Suppression de compte : immédiate pour un élève majeur ou un parent (avec ses enfants mineurs), par
  l'administrateur pour un enseignant. **Les sauvegardes gardent les données jusqu'à 14 jours, et
  restaurer une sauvegarde fait revenir les comptes supprimés** : les supprimer de nouveau après une
  restauration. Restent aussi le nom de l'enseignant sur les attestations déjà délivrées, et les
  actions du journal, sans adresse IP ni lien vers la personne. Les signalements d'une personne
  supprimée disparaissent. Un parent ne supprime pas un seul de ses enfants.
- Les attestations de fin de cours ne prouvent pas un niveau : les quiz se refont sans limite et le
  corrigé est montré. Elles se présentent comme non officielles et n'ont pas de vérification publique.
- Examens sans anti-triche : rien n'empêche l'aide extérieure ni le partage des questions. La note
  d'une copie entièrement en QCM est visible dès la remise.
- Bibliothèque publique : les PDF (30 Mo, 100 Mo par enseignant) sont gardés en base, sans antivirus ni
  relecture avant publication ; l'administration peut masquer ou retirer un contenu après coup. Une
  vidéo n'est qu'un lien https vers un site externe, ouvert dans un nouvel onglet : EduNova n'héberge
  aucune vidéo et ne contrôle pas ce que ce site affiche. Un élève qui n'a pas choisi sa classe voit
  tous les niveaux ; le filtre par classe n'empêche pas de mentir sur sa classe.
- Aucun audit de sécurité indépendant.

## Droit tunisien — à vérifier avec un juriste
La loi organique n° 2004-63 sur les données personnelles semble exiger, pour un enfant, le
consentement du tuteur **et l'autorisation du juge de la famille** (article 28, d'après une source de
presse : texte officiel non vérifié), et prévoit des sanctions pénales. Aucune conformité n'est
revendiquée. Consulter un juriste et l'INPDP avant d'ouvrir la plateforme à des mineurs.
