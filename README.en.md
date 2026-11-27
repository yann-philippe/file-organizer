[Version française](README.md)

# FILE ORGANIZER

Sort files into 12 target folders with global keyboard shortcuts or drag and drop, on Windows.

## Screenshots

![Repository](docs/images/2026-11-27-12_03_42-repositor.jpg)

![FILE ORGANIZER v4.0.1](docs/images/2026-11-27-12_03_49-file-organizer-v4.0.1.jpg)

## Features

- 12 target folders, usable through global keyboard shortcuts (Alt+1 to Alt+=) or drag and drop.
- Copy instead of move with Ctrl+Alt.
- Works with Windows Explorer, Directory Opus (through `dopusrt.exe`) and image viewers (XnView MP, Photos...).
- Safety check with Directory Opus: the operation is blocked if only a folder is returned (no selection).
- Persistent history of the last 50 operations, toggled with Alt+H.
- "Always on top" option.
- Export and import of the configuration as JSON.
- Automatic backup of the configuration and history at each launch (last 10 kept).
- Full log and `erreurs.log` file, with a clear message when an error occurs.
- Automatic carry-over of the configuration and history from older versions (copied, never deleted).

## Installation

Requirements: Windows 10 or 11 (64-bit) and an internet connection for the first build only. No Python installation is needed.

1. Unzip the project into a permanent folder, for example `D:\APPS\FILE_ORGANIZER\`.
2. Double-click `BUILD.bat`.
3. Start the application with `LANCER.bat` or `APP\FILE_ORGANIZER.exe`.
4. Optional: `CREER_RACCOURCI_BUREAU.bat` creates a desktop shortcut.

`BUILD.bat` downloads a portable Python 3.12 (official NuGet package) into the project's `_env` folder, installs the dependencies from `requirements.txt` there, then builds the executable into `APP`. It also adds tkinter (Tcl/Tk) to the portable Python by extracting the official `tcltk.msi` from python.org into `_env`. Nothing is installed on the system: Python, pip, caches, temporary files and PyInstaller all stay inside the project folder. The first run takes a few minutes.

### Updating

Close the application, then drag the zip of the new version onto `DEPOSER_LE_ZIP_ICI.bat`. The script compares versions, archives the zip in `_env\versions\`, replaces the sources and rebuilds. The `APP\DATA` folder is left untouched.

### Development mode

`LANCER_SANS_COMPILER.bat` runs `src\main.py` with the portable Python in `_env` (after a first `BUILD.bat`). To use another data folder, set the `FILE_ORGANIZER_DATA` environment variable.

## Usage

1. Start the application and assign a folder to each of the 12 targets.
2. Select one or more files in Explorer, Directory Opus or an image viewer.
3. Press the target shortcut (Alt+1 to Alt+=) to send the files, or Ctrl+Alt with the same key to copy them. Dropping files onto a target also works.
4. Alt+H shows the operation history.

Data is stored in `APP\DATA` and must not be deleted:

| Location | Content |
|----------|---------|
| `APP\DATA\config.json` | Targets and options |
| `APP\DATA\historique.json` | Last 50 operations |
| `APP\DATA\BACKUP\` | Automatic backups (last 10) |
| `APP\DATA\LOGS\` | Full log and `erreurs.log` |

See also `AIDE.md` (full guide, in French) and `INSTALLATION.md`.

## Project structure

```
assets/        application icon
src/           source code (main.py, file_organizer package)
tools/         PowerShell build and update scripts
BUILD.bat      portable Python download and build
LANCER.bat     starts the compiled executable
requirements.txt   pinned dependencies
```

## License

MIT

## Author

Yann PHILIPPE - FLOWIM
