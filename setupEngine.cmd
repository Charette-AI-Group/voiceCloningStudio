@echo off
REM Installs one extra voice model into engines\<name>\, the same way as the
REM Install... button next to the Model list in the app. Downloads resume where
REM they stopped, so it is safe to run again after a dropped connection.
REM Usage: setupEngine.cmd chatterbox   (or f5tts, zonos, openvoice)
setlocal
cd /d "%~dp0"

if "%~1"=="" (
    echo Usage: setupEngine.cmd chatterbox ^| f5tts ^| zonos ^| openvoice
    exit /b 2
)
if not exist ".venv\Scripts\python.exe" (
    echo Run setupEnv.cmd first.
    exit /b 1
)
".venv\Scripts\python.exe" -m voiceCloningStudio.services.voiceCloning.engines.engineSetup %*
exit /b %ERRORLEVEL%
