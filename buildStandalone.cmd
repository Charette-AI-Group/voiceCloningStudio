@echo off
REM Double-click this file to build dist\VoiceCloningStudio and the portable zip.
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Virtual environment not found. Run setupEnv.cmd first, then:
    echo    .venv\Scripts\python.exe -m pip install -e ".[dev,build]"
    pause
    exit /b 1
)

".venv\Scripts\python.exe" tools\buildStandalone.py
echo.
pause
