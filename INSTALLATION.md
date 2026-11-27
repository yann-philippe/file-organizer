# FILE ORGANIZER - Installation

## Prérequis

- Windows 10 ou 11 (64 bits)
- Connexion internet pour la première compilation uniquement
- Aucune installation de Python nécessaire

## Première installation

1. Décompresser le zip dans un dossier définitif, par exemple `D:\APPS\FILE_ORGANIZER\`.
2. Double-cliquer `BUILD.bat`.
   - Télécharge Python 3.12 portable (NuGet officiel) dans `_env\`.
   - Installe les dépendances figées de `requirements.txt` dans `_env\`.
   - Compile l'application dans `APP\`.
3. Lancer avec `LANCER.bat` ou `APP\FILE_ORGANIZER.exe`.
4. Optionnel : `CREER_RACCOURCI_BUREAU.bat`.

Rien n'est écrit hors du dossier du projet pendant la compilation (Python, pip, caches, fichiers temporaires et PyInstaller restent dans `_env\`).

## Reprise de l'ancienne configuration

Au premier lancement de la v4, si `APP\DATA\config.json` n'existe pas, l'application copie automatiquement l'ancienne configuration et l'ancien historique depuis :

- `C:\Users\<Nom>\.file_organizer_config.json`
- `C:\Users\<Nom>\.file_organizer_history.json`

Les anciens fichiers restent en place (copie, pas déplacement). Ils peuvent être supprimés à la main une fois la v4 vérifiée.

## Mise à jour du poste de production

1. Fermer FILE ORGANIZER.
2. Glisser le zip de la nouvelle version sur `DEPOSER_LE_ZIP_ICI.bat`.
3. Le script compare les versions, archive le zip dans `_env\versions\`, remplace `src`, `tools`, `assets` et les fichiers racine, puis recompile.

## Fichiers à ne jamais toucher

| Emplacement | Contenu |
|-------------|---------|
| `APP\DATA\` | Configuration, historique, sauvegardes, journaux |
| `_env\` | Python portable, dépendances, versions précédentes |

## Mode développement

`LANCER_SANS_COMPILER.bat` lance `src\main.py` avec le Python portable de `_env` (après un premier `BUILD.bat`). Les données utilisées sont aussi celles de `APP\DATA\`.

Pour tester avec un autre dossier de données : définir la variable d'environnement `FILE_ORGANIZER_DATA`.
