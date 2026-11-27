"""FILE ORGANIZER - point d'entrée"""

import sys
from pathlib import Path

# En développement, rendre le paquet importable depuis src/
if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from file_organizer import paths  # noqa: E402


def _excepthook(exc_type, exc_value, exc_tb):
    paths.report_error(exc_type, exc_value, exc_tb, show=True)


def run():
    sys.excepthook = _excepthook
    paths.prepare()
    from file_organizer.app import main
    main()


if __name__ == "__main__":
    run()
