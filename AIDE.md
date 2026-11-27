# FILE ORGANIZER - Guide complet d'utilisation

## Présentation

FILE ORGANIZER est une application de tri de fichiers. Elle permet de déplacer ou copier rapidement des fichiers vers des dossiers de destination prédéfinis, en utilisant le glisser-déposer ou des raccourcis clavier globaux.

L'application fonctionne selon trois modes complémentaires : un **mode Explorer** classique (sélection de fichiers dans l'Explorateur Windows), un **mode Directory Opus** (sélection dans DOpus) et un **mode Visionneuse** (navigation dans une visionneuse d'images avec une fenêtre Explorer ouverte en arrière-plan).

---

## Installation

Voir `INSTALLATION.md`. En bref : décompresser le zip, double-cliquer `BUILD.bat`, puis lancer avec `LANCER.bat`. Aucune installation de Python n'est nécessaire.

Mise à jour : glisser le zip de la nouvelle version sur `DEPOSER_LE_ZIP_ICI.bat`.

---

## Premier lancement

Au démarrage, l'interface est vide. Cliquez sur le bouton **➕ Ajouter une cible** pour créer votre premier dossier de destination. Vous pouvez configurer jusqu'à **12 cibles**, chacune identifiée par un numéro entre crochets et une couleur distincte.

---

## Les modes de fonctionnement

### Mode 1 - Explorer classique

Vous sélectionnez un ou plusieurs fichiers dans l'Explorateur Windows, puis vous utilisez un raccourci clavier ou le glisser-déposer pour les envoyer vers une cible.

**Avec raccourcis clavier :**

1. Ouvrez l'Explorateur Windows sur un dossier contenant vos fichiers.
2. Sélectionnez un ou plusieurs fichiers (clic, Ctrl+clic, Shift+clic).
3. Appuyez sur **Alt+1** à **Alt+=** pour déplacer vers la cible correspondante.

**Avec glisser-déposer :**

1. Sélectionnez des fichiers dans l'Explorateur.
2. Glissez-les sur l'un des carrés colorés de FILE ORGANIZER.

Pour **copier** au lieu de déplacer, maintenez **Ctrl** pendant le glisser-déposer, ou utilisez **Ctrl+Alt+1** à **Ctrl+Alt+=**.

### Mode 2 - Directory Opus

1. Dans les Paramètres (⚙️), section **Directory Opus**, indiquez le chemin de `dopusrt.exe` (bouton **Parcourir**, généralement `C:\Program Files\GPSoftware\Directory Opus\dopusrt.exe`).
2. Dans DOpus, sélectionnez vos fichiers.
3. Appuyez sur **Alt+1** à **Alt+=** (ou **Ctrl+Alt** pour copier).

FILE ORGANIZER demande à DOpus de copier les chemins sélectionnés dans le presse-papiers, puis les lit. Sécurité : si DOpus renvoie un seul dossier (signe qu'aucun fichier n'était sélectionné), l'opération est bloquée. Pour déplacer un dossier seul, utilisez le glisser-déposer.

### Mode 3 - Visionneuse + Explorer (mode hybride)

Ce mode est conçu pour trier des images rapidement. Il nécessite **deux fenêtres ouvertes simultanément** : une visionneuse d'images et un Explorateur Windows pointant vers le même dossier.

**Mise en place :**

1. Lancez FILE ORGANIZER et activez **📌 Toujours au premier plan** dans les Paramètres (⚙️).
2. Ouvrez l'Explorateur Windows sur le dossier contenant les images à trier (par exemple `D:\Photos\2025-01\`).
3. Double-cliquez sur une image pour l'ouvrir dans votre visionneuse (XnView MP, Photos, etc.).

**Utilisation :**

1. Naviguez entre les images avec les flèches ← → dans la visionneuse.
2. Appuyez sur **Alt+1** à **Alt+=** (ou **Ctrl+Alt** pour copier) pour envoyer l'image affichée.
3. FILE ORGANIZER extrait le nom du fichier depuis le titre de la visionneuse, le retrouve dans la fenêtre Explorer ouverte, puis le déplace.
4. La visionneuse passe automatiquement à l'image suivante.

**Pourquoi une fenêtre Explorer doit rester ouverte ?** La visionneuse n'expose pas le chemin complet du fichier de manière fiable. FILE ORGANIZER lit le nom du fichier dans la barre de titre de la visionneuse, puis cherche ce nom dans les fichiers listés par l'Explorateur Windows ouvert.

**Visionneuses supportées :** XnView MP, XnView classique, Photos (Windows 10/11), IrfanView, FastStone, ImageGlass, ACDSee, et toute application dont le titre de fenêtre contient le nom du fichier affiché.

**Formats d'images reconnus :** JPG, JPEG, PNG, GIF, BMP, WebP, TIFF, TIF, ICO, HEIC, RAW, CR2, NEF, ARW.

---

## Raccourcis clavier

Tous les raccourcis sont **globaux** : ils fonctionnent même quand FILE ORGANIZER n'est pas la fenêtre active.

### Déplacement

| Raccourci | Action |
|-----------|--------|
| **Alt+1** à **Alt+9** | Déplacer vers la cible [1] à [9] |
| **Alt+à** | Déplacer vers la cible [10] |
| **Alt+)** | Déplacer vers la cible [11] |
| **Alt+=** | Déplacer vers la cible [12] |

*Les touches à, ) et = correspondent à la rangée de chiffres d'un clavier AZERTY (sans Shift).*

### Copie

| Raccourci | Action |
|-----------|--------|
| **Ctrl+Alt+1** à **Ctrl+Alt+9** | Copier vers la cible [1] à [9] |
| **Ctrl+Alt+à** | Copier vers la cible [10] |
| **Ctrl+Alt+)** | Copier vers la cible [11] |
| **Ctrl+Alt+=** | Copier vers la cible [12] |

### Autres

| Raccourci | Action |
|-----------|--------|
| **Ctrl+Z** | Annuler la dernière opération |
| **Alt+H** | Ouvrir / fermer l'historique des opérations |

### Souris

| Action | Résultat |
|--------|----------|
| **Glisser-déposer** un fichier sur un carré | Déplacer le fichier |
| **Ctrl + Glisser-déposer** | Copier le fichier |
| **Clic droit** sur un carré | Menu contextuel (modifier / supprimer la cible) |
| **Clic molette** sur un carré | Ouvrir le dossier cible dans l'Explorateur |
| **Appui long + glisser** un carré vers un autre | Réorganiser (échanger) les cibles |

---

## Gestion des cibles

### Ajouter une cible

Cliquez sur **➕ Ajouter une cible** et sélectionnez un dossier. Maximum 12 cibles.

### Modifier une cible

Clic droit sur le carré → **✏️ Modifier**. Sélectionnez un nouveau dossier.

### Supprimer une cible

Clic droit sur le carré → **🗑️ Supprimer**. Une confirmation est demandée.

### Réorganiser les cibles

Faites un **appui long** (plus de 0.3 seconde) sur un carré, puis glissez-le vers un autre carré. Les deux cibles échangent leur position.

---

## Paramètres

Accessibles via le bouton **⚙️** en haut à droite.

### Auto-incrémenter si fichier existe

Si un fichier du même nom existe déjà dans la destination, FILE ORGANIZER ajoute un suffixe `_1`, `_2`, etc. Aucun fichier n'est jamais écrasé.

### Toujours au premier plan

Indispensable pour le mode visionneuse : la fenêtre de FILE ORGANIZER reste visible par-dessus les autres.

### Directory Opus

Chemin de `dopusrt.exe`, avec bouton **Parcourir** et bouton **✖** pour l'effacer.

### Exporter / Importer la configuration

Sauvegarde dans un fichier JSON : cibles, auto-incrémentation, toujours au premier plan, chemin de `dopusrt.exe`. L'import remplace la configuration actuelle (une confirmation est demandée). Les anciens exports (versions précédentes) restent importables.

---

## Historique et annulation

FILE ORGANIZER conserve un historique des **50 dernières opérations** (déplacements et copies), **conservé entre deux lancements**. Ouvrez-le ou fermez-le avec **Alt+H**.

Chaque opération peut être annulée individuellement depuis l'historique, ou utilisez **Ctrl+Z** pour annuler la dernière opération.

**Annuler un déplacement** ramène le fichier à son emplacement d'origine. **Annuler une copie** supprime la copie créée.

---

## Vérification d'intégrité

Chaque fichier déplacé ou copié fait l'objet d'une **vérification SHA-256**. En cas de différence (corruption), l'opération est annulée et un message d'erreur s'affiche. Les dossiers sont déplacés/copiés sans vérification de hash.

---

## Fichiers de l'application

| Fichier | Emplacement | Description |
|---------|-------------|-------------|
| Configuration | `APP\DATA\config.json` | Cibles, options, position de fenêtre |
| Historique | `APP\DATA\historique.json` | 50 dernières opérations |
| Sauvegardes | `APP\DATA\BACKUP\` | Copie automatique à chaque lancement (10 dernières) |
| Logs | `APP\DATA\LOGS\file_organizer.log` | Journal complet de toutes les opérations |
| Erreurs | `APP\DATA\LOGS\erreurs.log` | Erreurs inattendues |

---

## Dépannage

### Le raccourci Alt+N ne fait rien

Vérifiez qu'au démarrage le message « ⌨️ Raccourcis globaux actifs » apparaît brièvement. Sinon, lancez l'application en tant qu'administrateur.

### Directory Opus : « Aucun fichier sélectionné »

Vérifiez le chemin de `dopusrt.exe` dans les Paramètres et qu'au moins un fichier est sélectionné dans DOpus au moment du raccourci.

### Mode visionneuse : « Aucun fichier sélectionné dans l'Explorateur »

Vérifiez que :

- Une fenêtre **Explorer** est ouverte sur le **même dossier** que l'image affichée dans la visionneuse.
- La visionneuse affiche le nom du fichier dans sa barre de titre.
- L'Explorer est dans un **dossier concret** (pas Accès rapide, Ce PC, etc.).

### Erreur à l'import d'une configuration

Le fichier doit être un export de FILE ORGANIZER (contenant `targets`). Les cibles invalides (sans chemin ou numéro hors 1-12) sont ignorées et signalées dans les logs.

### Le fichier est trouvé mais le déplacement échoue

Consultez les logs. Causes courantes : dossier de destination inexistant, disque plein, permissions insuffisantes.

---

*FILE ORGANIZER v4.0.1 - Coded with ❤️ in Tours*
