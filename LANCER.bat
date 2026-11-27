@echo off
(
cd /d "%~dp0"
if not exist "%~dp0APP\FILE_ORGANIZER.exe" (
    echo.
    echo L'application n'est pas encore compilee : lancez d'abord BUILD.bat
    echo.
    pause
    exit /b 1
)
start "" "%~dp0APP\FILE_ORGANIZER.exe"
exit /b
)
