@echo off
REM Double-click this file to build the Windows installer, dist\VoiceCloningStudioSetup-<version>.exe.
REM Needs Inno Setup 6:  winget install JRSoftware.InnoSetup
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Virtual environment not found. Run setupEnv.cmd first, then:
    echo    .venv\Scripts\python.exe -m pip install -e ".[dev,build]"
    pause
    exit /b 1
)

".venv\Scripts\python.exe" tools\buildInstaller.py
echo.
pause
