@echo off
(
chcp 65001 >nul
title FILE ORGANIZER - Compilation
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\build.ps1"
echo.
pause
exit /b
)
