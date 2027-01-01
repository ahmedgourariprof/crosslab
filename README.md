# CrossLab — Organiser le cross scolaire

Application d'organisation sportive conçue à l'initiative d'Ahmed Gourari, professeur d'EPS. Édition universelle : chaque établissement définit son nom, ses dates, ses courses, ses listes et ses propres dossards. Les données saisies ne sont jamais publiées dans le dépôt GitHub.

## Utilisation en ligne ou hors connexion

Ouvrir `index.html` ou l'URL GitHub Pages. L'import CSV et Excel, les listes, les dossards, le pointage tactile, le nombre de tours, les résultats, le parcours et les notes sont stockés sur l'appareil. Les notes sont distinctes du classement sportif et modifiables. La PWA peut être installée sur navigateur compatible via le menu « Ajouter à l’écran d’accueil ». Chargez toutes les ressources en ligne avant de tester en mode avion.

GitHub Pages héberge uniquement l'interface statique, sans base de données ni authentification scolaire. Pour les inscriptions en ligne, ajoutez le lien de votre formulaire authentifié dans l'onglet « Inscriptions volontaires » et imprimez le QR code. Importez les listes dans CrossLab ou ajoutez les volontaires localement. Un formulaire externe et une authentification doivent être configurés par votre établissement.

## Jour J : synchronisation sur Wi-Fi local, sans Internet

1. Télécharger le dépôt, le décompresser sur l'ordinateur de la table de marque ; installer Python 3 si nécessaire.
2. Relier l'ordinateur et les tablettes à un routeur Wi-Fi de confiance, isolé d'Internet, fourni par l'établissement.
3. Dans le dossier, lancer `python server.py` (ou `python3 server.py`). Le terminal affiche les adresses et un code d'accès temporaire.
4. Sur le PC, ouvrir l'adresse localhost ; sur la tablette, ouvrir l'adresse IP du PC. Cliquer sur « Réseau local », entrer le code, choisir « Saisie / organisation » pour la tablette et « Lecture » pour l'ordinateur. Une seule tablette est autorisée à écrire à la fois ; déconnectez-la proprement avant d'utiliser la suivante.
5. Les résultats s'actualisent par interrogations régulières, environ toutes les 1,5 seconde. Les modifications sont sauvegardées dans `crosslab-data/state.json` sur l'ordinateur (ce dossier est ignoré par Git). La tablette de saisie conserve également une copie locale. Si le réseau se coupe, le voyant signale l'état ; sauvegardez avant tout changement d'appareil et ne remplacez jamais un état serveur contenant des résultats sans vérifier les deux copies.
6. Imprimez et exportez les classements. Sauvegardez le fichier local sur un support autorisé.

Le mode LAN utilise HTTP et un code temporaire, il doit être réservé au réseau dédié de l'école et ne doit pas être exposé au public. Demandez au service informatique un réseau protégé et, si nécessaire, HTTPS. Les navigateurs peuvent refuser la caméra en HTTP : utilisez une application caméra indépendante ou faites configurer HTTPS sur le réseau local. Le serveur local n’est pas un hébergeur public. Les appareils doivent avoir des horloges correctes.

## Vérification avant l'événement

Créer des courses fictives, importer une liste d'essai, valider une arrivée au dossard, simuler un doublon et une interruption Wi-Fi. Vérifiez le classement et la synchronisation depuis les appareils réels. N'enregistrez pas de données personnelles d'élèves dans le dépôt GitHub.

## Fichiers

- `index.html`, `app.js`, `style.css` : application
- `sync.js`, `server.py` : synchronisation locale facultative
- `sw.js`, `manifest.webmanifest`, `icon.svg` : PWA
- `qr.js` : code QR pour le lien d'inscription, pas pour chronométrer

Le générateur QR inclut le code de Kazuhiko Arase sous licence MIT (en-têtes d'origine conservés).
