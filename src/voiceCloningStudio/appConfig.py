"""Application configuration — paths, defaults, and metadata."""

from __future__ import annotations

import os
import sys
from pathlib import Path

appName = "Voice Cloning Studio"
appVersion = "0.7.0"
organizationName = "Charette-AI-Group"
windowsAppUserModelId = "CharetteAIGroup.VoiceCloningStudio"
# Set this environment variable to 1 to start without the splash screen.
noSplashEnvVar = "VCS_NO_SPLASH"

# Help > About contents
editorName = "Francois Charette, PhD"
aiAgentName = "Grok Bot"
copyrightHolder = "Charette AI Group, LLC"
# createNewApp rewrites the package name throughout, so this follows the repo
# it actually creates without anyone having to remember to edit it.
repoUrl = "https://github.com/Charette-AI-Group/voiceCloningStudio"
# Help > App Website: docs/index.html, served by GitHub Pages.
websiteUrl = "https://charette-ai-group.github.io/voiceCloningStudio/"

# Donate button, shared across the Charette AI Group applications so they look
# like they come from the same place.
donateUrl = "https://www.paypal.com/donate/?hosted_button_id=FEM4WLD7LHY36"
donateColour = "#f0b232"
donateTextColour = "#1f1e1b"
donatePressedColour = "#d9991f"

projectRoot = Path(__file__).resolve().parents[2]
if getattr(sys, "frozen", False):
    # A PyInstaller build unpacks its bundled files into sys._MEIPASS.
    bundleDir = Path(getattr(sys, "_MEIPASS", projectRoot))
    resourcesDir = bundleDir / "resources"
else:
    bundleDir = projectRoot
    resourcesDir = Path(__file__).resolve().parent / "resources"
# The app icon; both files are produced by tools/makeIcon.py (macOS has no use for .ico).
iconFile = resourcesDir / (
    "voiceCloningStudio.png" if sys.platform == "darwin" else "voiceCloningStudio.ico"
)

# Help > User Manual. The copy in the checkout is what a new app has, and it is
# enough: the menu item works from the first run rather than being a promise.
manualPath = bundleDir / "docs" / "manual" / "README.md"
# Publishing is opt-in. Set this once the manual is pushed somewhere that
# renders markdown - GitHub shows screenshots that a local .md opened in an
# editor does not - and the published copy becomes the preferred one, with the
# local copy as the offline fallback. Left empty it stays local and no network
# request is made at all, which is the honest default: a new app has nothing
# published yet, and deriving a URL from repoUrl would hand most apps an
# address that 404s and a wait to discover it.
#     manualUrl = f"{repoUrl}/blob/main/docs/manual/README.md"
manualUrl = ""
# How long to wait for the published copy before falling back to the local one.
manualTimeoutSeconds = 3.0
# The manual's text size in points, when it is shown by the app. The app's own
# labels are small, which is fine for them but not for reading pages, so it starts larger; the
# reader can change it, and the size chosen is remembered.
manualTextSize = 13
manualTextSizeRange = (9, 28)


def localManualPath(language: str) -> Path:
    """The manual in the interface language when there is one, else the English copy."""
    if language == "fr":
        frenchManual = manualPath.with_name("README.fr.md")
        if frenchManual.exists():
            return frenchManual
    return manualPath


windowTitle = appName
defaultWindowWidth = 900
defaultWindowHeight = 720


def documentsDir() -> Path:
    """The user's Documents folder, even when Windows moved it (OneDrive, for example)."""
    if sys.platform == "win32":
        try:
            import ctypes

            buffer = ctypes.create_unicode_buffer(260)
            # CSIDL_PERSONAL = 5, SHGFP_TYPE_CURRENT = 0
            if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buffer) == 0:
                return Path(buffer.value)
        except (AttributeError, OSError):
            pass
    return Path.home() / "Documents"


# Voice cloning work folders: Documents/Voice Cloning Studio, with a Models
# subfolder for the voice models (the Hugging Face cache). Created on first start.
studioDir = (
    Path(os.environ["VCS_STUDIO_DIR"])
    if os.environ.get("VCS_STUDIO_DIR")
    else documentsDir() / appName
)
# Files only the app itself uses: its settings and its log.
appDataDir = studioDir / "App Data"
settingsFile = appDataDir / "settings.ini"
logFile = appDataDir / "voiceCloningStudio.log"
voicesDir = studioDir / "voices"
workingDir = studioDir / "working"
# The Export dialog always opens here.
generatedVoicesDir = studioDir / "Generated Voices"
workingReferenceFile = workingDir / "currentReference.wav"
modelsDir = studioDir / "Models"
# Where earlier versions kept settings, the log, saved voices, and working files.
# Read once to copy them into Documents; never written to or removed.
legacyAppDataDir = Path(os.environ.get("APPDATA", str(Path.home()))) / appName
legacyVoicesDir = legacyAppDataDir / "voices"
legacyWorkingDir = legacyAppDataDir / "working"
defaultHubCacheDir = Path.home() / ".cache" / "huggingface" / "hub"
workbenchModelsDir = documentsDir() / "Voice Cloning Workbench" / "Models"
xttsModelName = "tts_models/multilingual/multi-dataset/xtts_v2"
xttsRepoId = "tts-hub/XTTS-v2"
modelLicenseUrl = "https://tts-hub.github.io/cpml"
recordSampleRate = 44100
minReferenceSeconds = 6.0
maxReferenceSeconds = 30.0
maxRecordSeconds = 60.0
# The Microphone Level slider, in decibels: 0 dB leaves the sound unchanged. The default
# is about the former 300%; it brings a quiet webcam microphone to a usable level and
# leaves room for loud words.
microphoneGainDefaultDb = 9.5
microphoneGainRangeDb = (-6.0, 18.0)
microphoneGainStepDb = 0.5
# The level meter, in dB below full scale: where it starts, under what nobody is
# speaking, and the green area for the loudest parts of speech.
meterFloorDecibels = -60.0
silenceDecibels = -30.0
goodLevelDecibels = (-12.0, -3.0)
sentencePauseSeconds = 0.25
maxChunkCharacters = 240
defaultSpeed = 1.0
speedMinimum = 0.5
speedMaximum = 2.0

# Extra voice models (Generate tab > Model). Each one lives in engines/<name>/
# with its own Python environment, so their packages never clash with the app's.
bundledEnginesDir = bundleDir / "engines"
if getattr(sys, "frozen", False):
    # Keep extra-model Python environments in a user-writable local folder
    # rather than next to the installed exe or inside OneDrive-synced Documents.
    enginesDir = Path(os.environ.get("LOCALAPPDATA", str(studioDir))) / appName / "engines"
else:
    enginesDir = projectRoot / "engines"
engineDownloadsDir = enginesDir / "downloads"
engineLogsDir = enginesDir / "logs"
# uv keeps its package cache here, on the same drive as the environments, so
# packages shared between engines (PyTorch above all) are stored once.
engineCacheDir = enginesDir / ".uvcache"
enginePythonDir = enginesDir / ".python"

