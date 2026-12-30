"""The shared coloured Play/Stop button, and its use in Reference Clip."""

from __future__ import annotations

import pytest

from voiceCloningStudio.services import languageService, themeService
from voiceCloningStudio.services.voiceCloning.inputLevelService import PeakTracker
from voiceCloningStudio.services.voiceCloning.playbackService import PlaybackService
from voiceCloningStudio.ui.voiceCloning.voiceTab import VoiceTab
from voiceCloningStudio.ui.widgets.playStopButton import PlayStopButton


class Stream:
    def __init__(self) -> None:
        self.active = True


class SilentBackend:
    def __init__(self) -> None:
        self.stream = Stream()
        self.stream.active = False
        self.fail = False

    def play(self, data, sampleRate: int) -> None:
        if self.fail:
            raise OSError("no speakers")
        self.stream.active = False
        self.stream = Stream()

    def stop(self) -> None:
        self.stream.active = False

    def get_stream(self) -> Stream:
        return self.stream


class FakeRecorder:
    def __init__(self, clip) -> None:
        self.clip = clip
        self.isRecording = False
        self.elapsedSeconds = 0.0
        self.gain = 1.0
        self.level = PeakTracker()

    def start(self, microphone=None) -> None:
        self.isRecording = True

    def stop(self):
        self.isRecording = False
        return self.clip


@pytest.fixture
def parts(qtbot, toneClip, tmp_path):
    backend = SilentBackend()
    recorder = FakeRecorder(toneClip(2.0))
    tab = VoiceTab(
        recorder=recorder,
        playback=PlaybackService(backend),
        previewPlayback=PlaybackService(backend),
    )
    qtbot.addWidget(tab)
    yield tab, backend
    tab.shutdown()


def luminance(colour) -> float:
    def channel(value: float) -> float:
        return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4

    return (
        0.2126 * channel(colour.redF())
        + 0.7152 * channel(colour.greenF())
        + 0.0722 * channel(colour.blueF())
    )


def contrast(first, second) -> float:
    a, b = sorted((luminance(first), luminance(second)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def testReferenceTogglePlaysStopsAndResetsAtTheEnd(parts, qtbot, toneClip) -> None:
    tab, backend = parts
    ref = tab.referenceView
    button = ref.playStopButton
    assert not button.isEnabled()
    assert ref.clipButtons.indexOf(ref.saveButton) == ref.clipButtons.indexOf(button) + 1

    ref.setClip(toneClip(2.0), "Clip", None)
    assert button.isEnabled() and button.text() == "Play"
    button.click()
    assert backend.stream.active and button.text() == "Stop"
    button.click()
    assert not backend.stream.active and button.text() == "Play"

    button.click()
    backend.stream.active = False
    qtbot.waitUntil(lambda: button.text() == "Play", timeout=5000)
    assert button.isEnabled()


def testRecordingDisablesTheReferenceToggle(parts, toneClip) -> None:
    tab, backend = parts
    ref = tab.referenceView
    ref.setClip(toneClip(2.0), "Clip", None)
    ref.playStopButton.click()

    ref.onRecordClicked()
    assert not backend.stream.active
    assert not ref.playStopButton.isEnabled()
    assert ref.playStopButton.text() == "Play"
    ref.onRecordClicked()
    assert ref.playStopButton.isEnabled()


def testSavedVoicePreviewTurnsTheReferenceToggleBackToPlay(parts, qtbot, toneClip) -> None:
    tab, backend = parts
    ref = tab.referenceView
    ref.setClip(toneClip(2.0), "Clip", None)
    tab.profilesView.service.saveProfile("Anna", toneClip(3.0))
    tab.profilesView.refreshProfiles()
    tab.profilesView.profileList.setCurrentRow(0)
    ref.playStopButton.click()
    saved = tab.profilesView.previewView.playStopButton

    saved.click()
    assert ref.playStopButton.text() == "Play"
    qtbot.waitUntil(lambda: tab.profilesView.previewView.isPlaying, timeout=5000)
    assert saved.text() == "Stop"
    assert ref.playStopButton.isEnabled()

    ref.playStopButton.click()
    assert ref.playStopButton.text() == "Stop"
    assert saved.text() == "Play"

    other = PlaybackService(backend)
    other.play(toneClip(1.0))
    qtbot.waitUntil(lambda: ref.playStopButton.text() == "Play", timeout=5000)


def testReferencePlaybackFailureIsReportedAndLeavesPlay(parts, toneClip) -> None:
    tab, backend = parts
    ref = tab.referenceView
    errors = []
    ref.errorMessage.connect(lambda title, message: errors.append(title))
    ref.setClip(toneClip(2.0), "Clip", None)
    backend.fail = True

    ref.playStopButton.click()

    assert errors == ["Playback Failed"]
    assert ref.playStopButton.text() == "Play"
    assert ref.playStopButton.isEnabled()


@pytest.mark.parametrize(
    ("language", "labels"), [("en", ("Play", "Stop")), ("fr", ("Écouter", "Arrêter"))]
)
def testBothTogglesChangeColourAndTextWithThemeAndLanguage(
    parts, qtbot, qapp, language, labels
) -> None:
    tab, _backend = parts
    buttons = [tab.referenceView.playStopButton, tab.profilesView.previewView.playStopButton]
    from PySide6.QtGui import QColor, QPalette

    languageService.setLanguage(language, persist=False)
    original = QPalette(qapp.palette())
    try:
        for dark in (False, True, False):
            palette = QPalette(original)
            window = QColor("#202020" if dark else "#f3f3f3")
            palette.setColor(QPalette.ColorRole.Window, window)
            tab.setPalette(palette)
            for button in buttons:
                button.setPalette(palette)
                assert isinstance(button, PlayStopButton)
                button.setEnabled(True)
                for playing in (False, True):
                    button.setPlaying(playing)
                    background, _border, text = button.colours()
                    assert button.text() == labels[int(playing)]
                    if playing:
                        assert background.red() > background.green()
                    else:
                        assert background.green() > background.red()
                    assert (background.lightness() < 128) == dark
                    assert contrast(background, text) >= 4.5
                enabled = button.colours()
                button.setEnabled(False)
                disabled = button.colours()
                assert disabled != enabled
                assert disabled[2] != enabled[2] or disabled[0] != enabled[0]
    finally:
        tab.setPalette(QPalette())
        for button in buttons:
            button.setPalette(QPalette())
        themeService.applyTheme("system")


def testToggleKeepsItsWidthAndMatchesNeighbourHeight(parts, qtbot, toneClip) -> None:
    tab, _backend = parts
    ref = tab.referenceView
    ref.setClip(toneClip(2.0), "Clip", None)
    tab.resize(900, 700)
    tab.show()
    qtbot.wait(50)
    button = ref.playStopButton
    before = (button.width(), button.height(), ref.saveButton.x())

    button.click()
    qtbot.wait(50)

    assert button.text() == "Stop"
    assert (button.width(), button.height(), ref.saveButton.x()) == before
    assert button.height() == ref.saveButton.height() == ref.recordButton.height()
