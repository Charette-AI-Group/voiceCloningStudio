@echo off
REM One-time setup: creates .venv and installs everything the app needs.
REM Safe to run again; it only installs what is missing or out of date.
setlocal
cd /d "%~dp0"

REM PyTorch with CUDA 13.0 support, for NVIDIA graphics cards. torchaudio stops
REM at 2.11, and it must match torch exactly, so both are pinned together.
set "TORCH_INDEX=https://download.pytorch.org/whl/cu130"
set "TORCH_PINS=torch==2.11.0 torchaudio==2.11.0"

if not exist ".venv\Scripts\python.exe" (
    echo Creating the virtual environment with Python 3.14...
    py -3.14 -m venv .venv || goto :failed
)

echo Installing PyTorch with graphics card support (about 2 GB)...
".venv\Scripts\python.exe" -m pip install %TORCH_PINS% --index-url %TORCH_INDEX% || goto :failed
REM coqui-tts checks that torchcodec is installed; 0.11 is the release made for torch 2.11.
".venv\Scripts\python.exe" -m pip install torchcodec==0.11.1 || goto :failed

echo Installing the app and its other packages...
".venv\Scripts\python.exe" -m pip install -e ".[dev]" || goto :failed

echo Creating the Voice Cloning Studio folders in Documents...
".venv\Scripts\python.exe" -c "from voiceCloningStudio.services.voiceCloning import studioFoldersService; studioFoldersService.prepareStudioFolders()" || goto :failed

echo.
echo Setup finished. Double-click runApp.cmd to start Voice Cloning Studio.
echo The extra voice models install from the Generate tab (Install...), or with
echo setupEngine.cmd followed by the model name.
pause
exit /b 0

:failed
echo.
echo Setup failed. Read the messages above, then run setupEnv.cmd again.
pause
exit /b 1
