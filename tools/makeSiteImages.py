"""Generate the still images used by the docs/ website.

    .venv\\Scripts\\python.exe tools\\makeSiteImages.py

Writes docs/img/. The pictures are grabbed from a real MainWindow filled with
made-up sample voices, so they cannot drift from the real UI. Everything is
written under a temporary studio folder, so the real voices and settings are
never touched. No sound is played and the microphone is not opened.
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

scratch = Path(tempfile.mkdtemp(prefix="vcsSite"))
os.environ["VCS_STUDIO_DIR"] = str(scratch / "studio")
os.environ["VCS_NO_SPLASH"] = "1"

import numpy as np  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from voiceCloningStudio import appConfig  # noqa: E402

# Do not copy the real model caches or earlier voices into the temporary folder.
appConfig.workbenchModelsDir = scratch / "noWorkbench"
appConfig.defaultHubCacheDir = scratch / "noHub"
appConfig.legacyAppDataDir = scratch / "noLegacy"
appConfig.legacyVoicesDir = appConfig.legacyAppDataDir / "voices"
appConfig.legacyWorkingDir = appConfig.legacyAppDataDir / "working"
appConfig.enginesDir = scratch / "engines"

import sounddevice as sd  # noqa: E402


class Stream:
    active = True


class SilentBackend:
    def __init__(self) -> None:
        self.stream = None

    def play(self, data, sr) -> None:
        self.stop()
        self.stream = Stream()

    def stop(self, *args, **kwargs) -> None:
        if self.stream:
            self.stream.active = False

    def get_stream(self):
        return self.stream


backend = SilentBackend()
sd.play = lambda data, samplerate=None, **kwargs: backend.play(data, samplerate)
sd.stop = backend.stop
sd.get_stream = backend.get_stream


def noMic(*args, **kwargs):
    raise RuntimeError("microphone disabled for site images")


sd.InputStream = noMic
sd.rec = noMic

from voiceCloningStudio.models.voiceModels import AudioClip  # noqa: E402
from voiceCloningStudio.services import languageService, themeService  # noqa: E402
from voiceCloningStudio.services.voiceCloning.playbackService import PlaybackService  # noqa: E402
from voiceCloningStudio.services.voiceCloning.voiceProfileService import (  # noqa: E402
    VoiceProfileService,
)
from voiceCloningStudio.ui.mainWindow import MainWindow  # noqa: E402

projectRoot = Path(__file__).resolve().parents[1]
imageDir = projectRoot / "docs" / "img"


def pump(app: QApplication, seconds: float) -> None:
    deadline = time.time() + seconds
    while time.time() < deadline:
        app.processEvents()
        time.sleep(0.02)


def saveWidget(widget, name: str) -> None:
    imageDir.mkdir(parents=True, exist_ok=True)
    widget.grab().save(str(imageDir / name), "PNG")
    print(f"wrote docs/img/{name}")


def clip(seconds: float) -> AudioClip:
    rate = 24000
    times = np.arange(int(rate * seconds)) / rate
    samples = (0.25 * np.sin(2 * np.pi * 180 * times)).astype(np.float32)
    return AudioClip(samples, rate)


def main() -> int:
    if not str(appConfig.studioDir).startswith(str(scratch)):
        print("Refusing to run: the studio folder is not the temporary one.", file=sys.stderr)
        return 1

    init = PlaybackService.__init__

    def silentInit(self, backend_=None) -> None:
        init(self, backend)

    PlaybackService.__init__ = silentInit

    app = QApplication(sys.argv)
    themeService.applyTheme(themeService.lightTheme)
    languageService.setLanguage(languageService.english, persist=False)

    service = VoiceProfileService()
    profiles = []
    for name, seconds in (("Anna", 8.0), ("Benoit", 11.0), ("Claire", 9.5)):
        profiles.append(service.saveProfile(name, clip(seconds)))

    window = MainWindow()
    window.resize(992, 662)
    window.show()
    pump(app, 8.0)

    voice = window.voiceTab
    voice.referenceView.setClip(clip(8.0), "Anna", profiles[0].audioPath)
    voice.profilesView.refreshProfiles()
    pump(app, 0.8)
    saveWidget(window, "voiceTab.png")

    window.tabs.setCurrentWidget(window.generateView)
    generate = window.generateView
    generate.scriptEdit.setPlainText(
        "Hello, this is a short sample.\nThe voice was cloned from a recording of Anna."
    )
    generate.consentCheck.setChecked(True)
    pump(app, 0.6)
    saveWidget(window, "generateTab.png")

    languageService.setLanguage(languageService.french, persist=False)
    window.tabs.setCurrentWidget(window.voiceTab)
    pump(app, 0.8)
    saveWidget(window, "voiceTabFr.png")

    icon = appConfig.resourcesDir / "voiceCloningStudio.png"
    shutil.copy2(icon, imageDir / "icon.png")
    print("wrote docs/img/icon.png")

    window.close()
    pump(app, 0.3)
    shutil.rmtree(scratch, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
