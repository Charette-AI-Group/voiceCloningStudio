"""Application configuration — paths, defaults, and metadata."""

from __future__ import annotations

import os
from pathlib import Path

appName = "Voice Cloning Studio"
appVersion = "0.1.0"
organizationName = "Charette-AI-Group"

# Help > About contents
editorName = "Francois Charette, PhD"
aiAgentName = "Claude - Opus 5"
copyrightHolder = "Charette AI Group, LLC"
# createNewApp rewrites the package name throughout, so this follows the repo
# it actually creates without anyone having to remember to edit it.
repoUrl = "https://github.com/Charette-AI-Group/voiceCloningStudio"

# Donate button, shared across the Charette AI Group applications so they look
# like they come from the same place.
donateUrl = "https://www.paypal.com/donate/?hosted_button_id=FEM4WLD7LHY36"
donateColour = "#f0b232"
donateTextColour = "#1f1e1b"
donatePressedColour = "#d9991f"

projectRoot = Path(__file__).resolve().parents[2]
resourcesDir = Path(__file__).resolve().parent / "resources"

# Help > User Manual. The copy in the checkout is what a new app has, and it is
# enough: the menu item works from the first run rather than being a promise.
manualPath = projectRoot / "docs" / "manual" / "README.md"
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

appDataDir = Path(os.environ.get("APPDATA", str(Path.home()))) / appName
settingsFile = appDataDir / "settings.ini"
windowTitle = appName
defaultWindowWidth = 900
defaultWindowHeight = 720
logFile = appDataDir / "voiceCloningStudio.log"

# Voice cloning. Saved voices live with the settings; the model itself is
# downloaded by coqui-tts into %LOCALAPPDATA%\tts on first use.
voicesDir = appDataDir / "voices"
workingDir = appDataDir / "working"
workingReferenceFile = workingDir / "currentReference.wav"
xttsModelName = "tts_models/multilingual/multi-dataset/xtts_v2"
xttsRepoId = "tts-hub/XTTS-v2"
xttsModelSize = "about 2 GB"
modelLicenseUrl = "https://tts-hub.github.io/cpml"
modelLicenseNote = (
    "The XTTS v2 voice model is licensed for non-commercial use only (Coqui Public Model "
    "License). Only clone voices you have permission to use, such as your own."
)
recordSampleRate = 44100
minReferenceSeconds = 6.0
maxReferenceSeconds = 30.0
maxRecordSeconds = 60.0
sentencePauseSeconds = 0.25
maxChunkCharacters = 240
defaultLanguage = "en"
defaultSpeed = 1.0
speedMinimum = 0.5
speedMaximum = 2.0
# XTTS v2 languages that work without extra packages. Chinese, Japanese and
# Korean need additional text tools and are left out until they are installed.
languageChoices: dict[str, str] = {
    "en": "English",
    "fr": "French",
    "es": "Spanish",
    "de": "German",
    "it": "Italian",
    "pt": "Portuguese",
    "nl": "Dutch",
    "pl": "Polish",
    "cs": "Czech",
    "hu": "Hungarian",
    "tr": "Turkish",
    "ru": "Russian",
    "ar": "Arabic",
    "hi": "Hindi",
}
audioFileFilter = "Audio Files (*.wav *.mp3 *.m4a *.flac *.ogg);;All Files (*)"
