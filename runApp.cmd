@echo off
REM Double-click this file to launch the app (no terminal needed).
setlocal

REM pythonw.exe runs the GUI without keeping a console window open.
set "VENV_PYW=%~dp0.venv\Scripts\pythonw.exe"

if not exist "%VENV_PYW%" (
    echo Virtual environment not found. Run the one-time setup first:
    echo.
    echo     double-click setupEnv.cmd ^(see README.md^)
    echo.
    pause
    exit /b 1
)

start "" "%VENV_PYW%" -m voiceCloningStudio.main
