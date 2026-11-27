# FILE ORGANIZER - TODOLIST

## À faire

- Vérifier sur le poste de production la première compilation v4 (Python portable, tkinter, tkinterdnd2).
- Vérifier la migration de la configuration et de l'historique depuis l'ancien emplacement.
- Restauration d'une sauvegarde depuis l'interface (aujourd'hui : copie manuelle depuis `APP\DATA\BACKUP\`).
- Choix d'un dossier de sauvegarde externe dans les Paramètres.

## Fait

- 4.0.1 : tkinter ajouté au Python portable par BUILD (tcltk.msi officiel).
- 4.0.0 : structure de livraison (Python portable, `_env`, `APP`, mise à jour par zip), données dans `APP\DATA`, migration auto, sauvegarde au lancement, journal d'erreurs, icône, dépendances figées.
- 3.20.1 : import de configuration JSON corrigé, export / import complets.
- 3.20.0 : Directory Opus, historique persistant, Alt+H toggle, garde-fou dossier seul.
