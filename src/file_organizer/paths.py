"""Emplacements de l'application : exe, assets, DATA

- Compilé (PyInstaller --onedir) : DATA est à côté de l'exe -> APP\\DATA
- Développement : <projet>\\APP\\DATA
- Variable d'environnement FILE_ORGANIZER_DATA : force un autre dossier (tests)
"""

import os
import sys
import shutil
import traceback
from datetime import datetime
from pathlib import Path

ENV_DATA = "FILE_ORGANIZER_DATA"
BACKUP_KEEP = 10

# Anciens emplacements (versions <= 3.20.x), migrés au premier lancement
LEGACY_CONFIG = Path.home() / ".file_organizer_config.json"
LEGACY_HISTORY = Path.home() / ".file_organizer_history.json"


def is_frozen():
    return getattr(sys, "frozen", False)


def exe_dir():
    """Dossier de l'exe (compilé) ou racine du projet (développement)"""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    # src/file_organizer/paths.py -> racine du projet
    return Path(__file__).resolve().parents[2]


def assets_dir():
    if is_frozen():
        return Path(getattr(sys, "_MEIPASS", exe_dir())) / "assets"
    return exe_dir() / "assets"


def asset(name):
    return assets_dir() / name


def data_dir():
    forced = os.environ.get(ENV_DATA, "").strip()
    if forced:
        d = Path(forced)
    elif is_frozen():
        d = exe_dir() / "DATA"
    else:
        d = exe_dir() / "APP" / "DATA"
    d.mkdir(parents=True, exist_ok=True)
    return d


def logs_dir():
    d = data_dir() / "LOGS"
    d.mkdir(parents=True, exist_ok=True)
    return d


def config_file():
    return data_dir() / "config.json"


def history_file():
    return data_dir() / "historique.json"


def log_file():
    return logs_dir() / "file_organizer.log"


def error_log_file():
    return logs_dir() / "erreurs.log"


def backup_dir():
    d = data_dir() / "BACKUP"
    d.mkdir(parents=True, exist_ok=True)
    return d


def migrate_legacy():
    """Copier (jamais déplacer) la config et l'historique des anciennes versions"""
    for old, new in ((LEGACY_CONFIG, config_file()), (LEGACY_HISTORY, history_file())):
        try:
            if old.exists() and not new.exists():
                shutil.copy2(old, new)
        except Exception:
            report_error(*sys.exc_info())


def backup_data():
    """Sauvegarde automatique au lancement, rotation des BACKUP_KEEP dernières"""
    sources = [f for f in (config_file(), history_file()) if f.exists()]
    if not sources:
        return
    try:
        target = backup_dir() / datetime.now().strftime("%Y-%m-%d_%H%M%S")
        target.mkdir(parents=True, exist_ok=True)
        for f in sources:
            shutil.copy2(f, target / f.name)
        snapshots = sorted(p for p in backup_dir().iterdir() if p.is_dir())
        for old in snapshots[:-BACKUP_KEEP]:
            shutil.rmtree(old, ignore_errors=True)
    except Exception:
        report_error(*sys.exc_info())


def prepare():
    """À appeler au démarrage, avant l'interface"""
    data_dir()
    logs_dir()
    migrate_legacy()
    backup_data()


def report_error(exc_type, exc_value, exc_tb, show=False):
    """Écrire l'erreur dans DATA\\LOGS\\erreurs.log et prévenir l'utilisateur si demandé"""
    text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
    try:
        with open(error_log_file(), "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now():%Y-%m-%d %H:%M:%S}]\n{text}\n")
    except Exception:
        pass
    if show:
        try:
            from tkinter import messagebox
            messagebox.showerror(
                "FILE ORGANIZER - Erreur",
                f"Une erreur est survenue :\n{exc_value}\n\n"
                f"Détail enregistré dans :\n{error_log_file()}"
            )
        except Exception:
            pass
