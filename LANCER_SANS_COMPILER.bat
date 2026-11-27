@echo off
(
chcp 65001 >nul
title FILE ORGANIZER - Mode developpement
cd /d "%~dp0"
set "PYEXE="
for /d %%D in ("%~dp0_env\python-*") do if exist "%%D\python.exe" set "PYEXE=%%D\python.exe"
if not defined PYEXE (
    echo.
    echo Python portable absent : lancez d'abord BUILD.bat une fois.
    echo.
    pause
    exit /b 1
)
set "PYTHONNOUSERSITE=1"
set "PYTHONPYCACHEPREFIX=%~dp0_env\pycache"
set "TEMP=%~dp0_env\tmp"
set "TMP=%~dp0_env\tmp"
call "%%PYEXE%%" "%~dp0src\main.py"
if errorlevel 1 pause
exit /b
)
