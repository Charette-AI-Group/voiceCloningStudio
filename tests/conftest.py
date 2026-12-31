"""Shared pytest configuration."""

from __future__ import annotations

import tempfile
import threading
from pathlib import Path

import numpy as np
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.voiceModels import AudioClip, DeviceInfo, DeviceInventory
from voiceCloningStudio.services import languageService
from voiceCloningStudio.services.voiceCloning import deviceService, microphoneService

# Each test gets its own folders below. This is what is left between and after
# tests: a background task that finishes late must not reach the user's files.
spareDir = Path(tempfile.mkdtemp(prefix="vcsTests"))
appConfig.studioDir = spareDir / "studio"
appConfig.appDataDir = appConfig.studioDir / "App Data"
appConfig.settingsFile = appConfig.appDataDir / "settings.ini"
appConfig.logFile = appConfig.appDataDir / "voiceCloningStudio.log"
appConfig.legacyAppDataDir = spareDir / "oldAppData"
appConfig.legacyVoicesDir = appConfig.legacyAppDataDir / "voices"
appConfig.legacyWorkingDir = appConfig.legacyAppDataDir / "working"
appConfig.voicesDir = appConfig.studioDir / "voices"
appConfig.workingDir = appConfig.studioDir / "working"
appConfig.workingReferenceFile = appConfig.workingDir / "currentReference.wav"
appConfig.generatedVoicesDir = appConfig.studioDir / "Generated Voices"
appConfig.modelsDir = appConfig.studioDir / "Models"
appConfig.defaultHubCacheDir = spareDir / "defaultHub"
appConfig.workbenchModelsDir = spareDir / "workbenchModels"


@pytest.fixture(scope="session")
def qapp() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    yield app


@pytest.fixture(autouse=True)
def isolatedSettings(tmp_path, monkeypatch):
    """Keep tests out of the real settings file."""
    monkeypatch.setattr(appConfig, "settingsFile", tmp_path / "settings.ini")


@pytest.fixture(autouse=True)
def isolatedVoiceData(tmp_path, monkeypatch):
    """Keep saved voices, working clips, settings, and the log out of the real folders."""
    monkeypatch.setattr(appConfig, "voicesDir", tmp_path / "voices")
    monkeypatch.setattr(appConfig, "workingDir", tmp_path / "working")
    monkeypatch.setattr(
        appConfig, "workingReferenceFile", tmp_path / "working" / "currentReference.wav"
    )
    monkeypatch.setattr(
        appConfig, "logFile", tmp_path / "studio" / "App Data" / "voiceCloningStudio.log"
    )
    # Never see, or start, the voice models really installed under engines/.
    monkeypatch.setattr(appConfig, "enginesDir", tmp_path / "engines")
    monkeypatch.setattr(appConfig, "engineLogsDir", tmp_path / "engines" / "logs")
    monkeypatch.setattr(appConfig, "engineDownloadsDir", tmp_path / "engines" / "downloads")
    # Never touch the real Documents folder or copy the real models.
    monkeypatch.setattr(appConfig, "studioDir", tmp_path / "studio")
    monkeypatch.setattr(appConfig, "generatedVoicesDir",
                        tmp_path / "studio" / "Generated Voices")
    monkeypatch.setattr(appConfig, "modelsDir", tmp_path / "studio" / "Models")
    monkeypatch.setattr(appConfig, "appDataDir", tmp_path / "studio" / "App Data")
    monkeypatch.setattr(appConfig, "legacyAppDataDir", tmp_path / "legacy")
    monkeypatch.setattr(appConfig, "legacyVoicesDir", tmp_path / "legacy" / "voices")
    monkeypatch.setattr(appConfig, "legacyWorkingDir", tmp_path / "legacy" / "working")
    monkeypatch.setattr(appConfig, "defaultHubCacheDir", tmp_path / "defaultHub")
    monkeypatch.setattr(appConfig, "workbenchModelsDir", tmp_path / "workbenchModels")


@pytest.fixture(autouse=True)
def fakeDeviceCheck(monkeypatch):
    """The real check imports torch, which takes seconds; windows under test get a CPU."""
    monkeypatch.setattr(deviceService, "detectDevice", lambda: DeviceInfo("cpu", "Test"))
    monkeypatch.setattr(
        deviceService,
        "detectDevices",
        lambda: DeviceInventory(devices=(DeviceInfo("cpu", "Test"),)),
    )


def inputDevice(name: str, hostApi: int, inputs: int = 2) -> dict:
    return {"name": name, "hostapi": hostApi, "max_input_channels": inputs}


class FakeSoundDevice:
    """Stands in for sounddevice's device list: an MME and a WASAPI view of two mics."""

    def __init__(self) -> None:
        self.hostApis = [
            {"name": "MME", "default_input_device": 1},
            {"name": "Windows WASAPI", "default_input_device": 3},
        ]
        self.devices = [
            inputDevice("Microsoft Sound Mapper - Input", 0),
            inputDevice("Microphone (HD Pro Webcam C920)", 0),
            inputDevice("Speakers (Realtek Audio)", 1, inputs=0),
            inputDevice("Microphone (HD Pro Webcam C920)", 1),
            inputDevice("Headset Microphone (USB Audio)", 1),
        ]
        self.restarts = 0
        self.stopCount = 0
        self.failWith: Exception | None = None

    def query_hostapis(self) -> list[dict]:
        if self.failWith is not None:
            raise self.failWith
        return self.hostApis

    def query_devices(self) -> list[dict]:
        return self.devices

    def stop(self) -> None:
        self.stopCount += 1

    def _terminate(self) -> None:
        self.restarts += 1

    def _initialize(self) -> None:
        pass


@pytest.fixture(autouse=True)
def fakeSoundDevice(monkeypatch) -> FakeSoundDevice:
    """No test lists, or restarts, the real audio devices."""
    fake = FakeSoundDevice()
    monkeypatch.setattr(microphoneService, "loadBackend", lambda: fake)
    return fake


@pytest.fixture(autouse=True)
def englishInterface(qapp, isolatedSettings):
    """Every test starts, and ends, in English; the language is app-wide state."""
    # isolatedSettings first: the reset at the end switches the spoken language too,
    # and that must land in the temporary settings, not the real ones.
    del isolatedSettings
    languageService.setLanguage(languageService.english, persist=False)
    yield
    languageService.setLanguage(languageService.english, persist=False)


def makeTone(seconds: float = 1.0, sampleRate: int = 24000) -> AudioClip:
    times = np.arange(int(seconds * sampleRate)) / sampleRate
    return AudioClip((0.5 * np.sin(2 * np.pi * 220 * times)).astype(np.float32), sampleRate)


@pytest.fixture
def toneClip():
    """A factory for sine-wave clips: toneClip(seconds)."""
    return makeTone


class FakeEngine:
    """Stands in for XttsEngine: no model, no torch, instant answers."""

    def __init__(self) -> None:
        self.isLoaded = False
        self.sampleRate = 100
        self.loadCount = 0
        self.voices: list[Path] = []
        self.spoken: list[tuple[str, str, float]] = []
        self.failWith: Exception | None = None
        # When set, speak() waits for it - lets a test cancel mid-run.
        self.gate: threading.Event | None = None
        self.speakStarted = threading.Event()

    def load(self, device: DeviceInfo) -> None:
        self.loadCount += 1
        self.isLoaded = True

    def prepareVoice(self, referencePath: Path) -> None:
        self.voices.append(referencePath)

    def speak(self, text: str, language: str, speed: float) -> np.ndarray:
        self.speakStarted.set()
        if self.gate is not None:
            self.gate.wait(5)
        if self.failWith is not None:
            raise self.failWith
        self.spoken.append((text, language, speed))
        return np.full(50, 0.5, dtype=np.float32)


@pytest.fixture
def fakeEngine() -> FakeEngine:
    return FakeEngine()


class FakePlayback:
    def __init__(self) -> None:
        self.played: list[AudioClip] = []
        self.stopCount = 0
        self.isPlaying = False

    def play(self, clip: AudioClip) -> None:
        self.played.append(clip)
        self.isPlaying = True

    def stop(self) -> None:
        self.stopCount += 1
        self.isPlaying = False


@pytest.fixture
def fakePlayback() -> FakePlayback:
    return FakePlayback()


@pytest.fixture
def referenceWav(tmp_path, toneClip) -> Path:
    """A real 8-second WAV on disk to use as a reference clip."""
    from voiceCloningStudio.services.voiceCloning.audioFileService import saveWav

    return saveWav(toneClip(8.0), tmp_path / "reference.wav")


@pytest.fixture(autouse=True)
def restoreColorScheme(qapp):
    """A forced colour scheme is global; put it back after every test."""
    yield
    qapp.styleHints().unsetColorScheme()


@pytest.fixture
def observableColorScheme(qapp) -> bool:
    """Whether this platform plugin reports a forced colour scheme back.

    The offscreen plugin accepts setColorScheme and then still answers
    Unknown, and createNewApp runs the suite that way - so asserting on what
    Qt ended up painting with would fail a brand new app over something that
    works. Tests that want to observe the result skip when this is False; what
    the service actually does is covered separately, with no platform involved.
    """
    hints = qapp.styleHints()
    hints.setColorScheme(Qt.ColorScheme.Dark)
    supported = hints.colorScheme() == Qt.ColorScheme.Dark
    hints.unsetColorScheme()
    return supported

