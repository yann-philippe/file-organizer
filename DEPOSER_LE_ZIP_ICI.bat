@echo off
(
chcp 65001 >nul
title FILE ORGANIZER - Mise a jour
cd /d "%~dp0"
if "%~1"=="" (
    echo.
    echo Glissez le zip d'une nouvelle version sur ce fichier.
    echo.
    pause
    exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\update.ps1" -ZipPath "%~1"
echo.
pause
exit /b
)
