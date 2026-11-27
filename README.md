[English version](README.en.md)

# FILE ORGANIZER

Tri de fichiers vers 12 dossiers cibles par raccourcis clavier globaux ou par glisser-déposer, sous Windows.

## Captures

![Dépôt du projet](docs/images/2026-11-27-12_03_42-repositor.jpg)

![FILE ORGANIZER v4.0.1](docs/images/2026-11-27-12_03_49-file-organizer-v4.0.1.jpg)

## Fonctionnalités

- 12 dossiers cibles, utilisables par raccourcis clavier globaux (Alt+1 à Alt+=) ou par glisser-déposer.
- Copie au lieu du déplacement avec Ctrl+Alt.
- Compatible avec l'Explorateur Windows, Directory Opus (via `dopusrt.exe`) et les visionneuses d'images (XnView MP, Photos...).
- Sécurité avec Directory Opus : l'opération est bloquée si seul un dossier est renvoyé (aucune sélection).
- Historique persistant des 50 dernières opérations, ouvert et fermé avec Alt+H.
- Option « Toujours au premier plan ».
- Export et import de la configuration au format JSON.
- Sauvegarde automatique de la configuration et de l'historique à chaque lancement (10 dernières conservées).
- Journal complet et fichier `erreurs.log`, avec message clair en cas d'erreur.
- Reprise automatique de la configuration et de l'historique des anciennes versions (copie, sans suppression).

## Installation

Prérequis : Windows 10 ou 11 (64 bits) et une connexion internet pour la première compilation uniquement. Aucune installation de Python n'est nécessaire.

1. Décompresser le projet dans un dossier définitif, par exemple `D:\APPS\FILE_ORGANIZER\`.
2. Double-cliquer `BUILD.bat`.
3. Lancer l'application avec `LANCER.bat` ou `APP\FILE_ORGANIZER.exe`.
4. Optionnel : `CREER_RACCOURCI_BUREAU.bat` crée un raccourci sur le bureau.

`BUILD.bat` télécharge un Python 3.12 portable (paquet NuGet officiel) dans le dossier `_env` du projet, y installe les dépendances de `requirements.txt`, puis compile l'exécutable dans `APP`. Il ajoute aussi tkinter (Tcl/Tk) au Python portable en extrayant le `tcltk.msi` officiel de python.org dans `_env`. Rien n'est installé sur le système : Python, pip, caches, fichiers temporaires et PyInstaller restent dans le dossier du projet. La première exécution prend quelques minutes.

### Mise à jour

Fermer l'application, puis glisser le zip de la nouvelle version sur `DEPOSER_LE_ZIP_ICI.bat`. Le script compare les versions, archive le zip dans `_env\versions\`, remplace les sources et recompile. Le dossier `APP\DATA` n'est pas modifié.

### Mode développement

`LANCER_SANS_COMPILER.bat` lance `src\main.py` avec le Python portable de `_env` (après un premier `BUILD.bat`). Pour utiliser un autre dossier de données, définir la variable d'environnement `FILE_ORGANIZER_DATA`.

## Utilisation

1. Lancer l'application et associer un dossier à chacune des 12 cibles.
2. Sélectionner un ou plusieurs fichiers dans l'Explorateur, Directory Opus ou une visionneuse d'images.
3. Appuyer sur le raccourci de la cible (Alt+1 à Alt+=) pour envoyer les fichiers, ou sur Ctrl+Alt avec le même numéro pour les copier. Le glisser-déposer sur une cible est aussi possible.
4. Alt+H affiche l'historique des opérations.

Les données sont stockées dans `APP\DATA` et ne doivent pas être supprimées :

| Emplacement | Contenu |
|-------------|---------|
| `APP\DATA\config.json` | Cibles et options |
| `APP\DATA\historique.json` | 50 dernières opérations |
| `APP\DATA\BACKUP\` | Sauvegardes automatiques (10 dernières) |
| `APP\DATA\LOGS\` | Journal complet et `erreurs.log` |

Voir aussi `AIDE.md` (guide complet) et `INSTALLATION.md`.

## Structure du projet

```
assets/        icône de l'application
src/           code source (main.py, paquet file_organizer)
tools/         scripts PowerShell de compilation et de mise à jour
BUILD.bat      téléchargement de Python portable et compilation
LANCER.bat     lancement de l'exécutable compilé
requirements.txt   dépendances figées
```

## Licence

MIT

## Auteur

Yann PHILIPPE - FLOWIM
