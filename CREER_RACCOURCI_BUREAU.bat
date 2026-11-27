@echo off
(
chcp 65001 >nul
cd /d "%~dp0"
if not exist "%~dp0APP\FILE_ORGANIZER.exe" (
    echo.
    echo Lancez d'abord BUILD.bat
    echo.
    pause
    exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ws = New-Object -ComObject WScript.Shell; $sc = $ws.CreateShortcut([IO.Path]::Combine([Environment]::GetFolderPath('Desktop'), 'FILE ORGANIZER.lnk')); $sc.TargetPath = '%~dp0APP\FILE_ORGANIZER.exe'; $sc.WorkingDirectory = '%~dp0APP'; $sc.IconLocation = '%~dp0APP\FILE_ORGANIZER.exe,0'; $sc.Save()"
if errorlevel 1 (
    echo Impossible de creer le raccourci.
) else (
    echo OK - Raccourci FILE ORGANIZER cree sur le Bureau.
)
echo.
pause
exit /b
)
