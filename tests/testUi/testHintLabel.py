"""The advice above the Reference Clip group."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QColor, QPalette

from voiceCloningStudio.services import languageService, themeService
from voiceCloningStudio.services.voiceCloning.inputLevelService import PeakTracker
from voiceCloningStudio.services.voiceCloning.playbackService import PlaybackService
from voiceCloningStudio.ui.voiceCloning.voiceTab import VoiceTab

englishHint = (
    "Use 6 to 30 seconds of clear speech from one person, with no music or background noise."
)
frenchHint = (
    "Utilisez de 6 à 30 secondes de parole claire d'une seule personne, "
    "sans musique ni bruit de fond."
)


class FakeRecorder:
    def __init__(self) -> None:
        self.isRecording = False
        self.elapsedSeconds = 0.0
        self.gain = 1.0
        self.level = PeakTracker()


class SilentBackend:
    def play(self, data, sampleRate: int) -> None:
        pass

    def stop(self) -> None:
        pass


def luminance(colour: QColor) -> float:
    def channel(value: float) -> float:
        return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4

    return (
        0.2126 * channel(colour.redF())
        + 0.7152 * channel(colour.greenF())
        + 0.0722 * channel(colour.blueF())
    )


def contrast(first: QColor, second: QColor) -> float:
    lighter, darker = sorted((luminance(first), luminance(second)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


@pytest.fixture
def tab(qtbot):
    backend = SilentBackend()
    view = VoiceTab(
        recorder=FakeRecorder(),
        playback=PlaybackService(backend),
        previewPlayback=PlaybackService(backend),
    )
    qtbot.addWidget(view)
    view.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    view.resize(992, 662)
    view.show()
    qtbot.wait(50)
    yield view
    view.shutdown()


def assertAboveGroup(tab: VoiceTab) -> None:
    ref = tab.referenceView
    hint = ref.hintLabel
    assert not ref.group.isAncestorOf(hint)
    hintBottom = hint.mapTo(tab, QPoint(0, hint.height())).y()
    groupTop = ref.group.mapTo(tab, QPoint(0, 0)).y()
    assert hintBottom <= groupTop


def testHintIsAboveTheReferenceGroupAndTranslates(tab) -> None:
    ref = tab.referenceView
    hint = ref.hintLabel
    assert hint.isVisible()
    assertAboveGroup(tab)
    assert ref.group.layout().itemAt(ref.group.layout().count() - 1).layout() is ref.clipButtons
    assert hint.text() == englishHint
    assert hint.font().italic()
    assert not ref.clipInfoLabel.font().italic()
    assert hint.font().family() == ref.clipInfoLabel.font().family()

    languageService.setLanguage("fr", persist=False)
    assert hint.text() == frenchHint
    languageService.setLanguage("en", persist=False)
    assert hint.text() == englishHint


def testHintWrapsWhenTheTabIsNarrow(tab, qtbot) -> None:
    ref = tab.referenceView
    hint = ref.hintLabel
    languageService.setLanguage("fr", persist=False)
    qtbot.wait(50)
    assert hint.wordWrap()
    tab.resize(2000, 662)
    qtbot.wait(50)
    wideHeight = hint.height()

    hint.setFixedWidth(350)
    qtbot.wait(50)
    ref.layout().activate()
    qtbot.wait(50)
    assert hint.height() > wideHeight
    assert hint.height() >= hint.heightForWidth(hint.width())
    assertAboveGroup(tab)

def testHintColourFollowsLiveThemeChanges(tab, qtbot, qapp, observableColorScheme) -> None:
    if not observableColorScheme:
        pytest.skip("This platform does not report colour scheme changes")
    hint = tab.referenceView.hintLabel
    seen = []
    for theme in ("light", "dark", "light"):
        themeService.applyTheme(theme)
        qtbot.wait(100)
        background = qapp.palette().color(QPalette.ColorRole.Window)
        normal = qapp.palette().color(QPalette.ColorRole.WindowText)
        colour = hint.hintColour()
        assert (background.lightness() < 128) == (theme == "dark")
        assert colour != normal
        assert contrast(colour, background) >= 4.5

        image = hint.grab().toImage()
        rendered = [
            image.pixelColor(x, y) for y in range(image.height()) for x in range(image.width())
        ]
        assert any(
            max(abs(p.red() - colour.red()), abs(p.green() - colour.green()),
                abs(p.blue() - colour.blue())) <= 8
            for p in rendered
        )
        seen.append(colour.name())
    assert seen[0] == seen[2] != seen[1]


def testTopSectionTitleInEnglishAndFrench(tab) -> None:
    group = tab.referenceView.group
    assert group.title() == "Voice Recording"
    languageService.setLanguage("fr", persist=False)
    assert group.title() == "Enregistrement de la voix"
    languageService.setLanguage("en", persist=False)
    assert group.title() == "Voice Recording"


def testClipInfoIsBelowSavedVoices(tab, qtbot, toneClip) -> None:
    ref = tab.referenceView
    profiles = tab.profilesView
    info = ref.clipInfoLabel
    assert info.isVisible()
    assert info.parentWidget() is tab
    assert not ref.group.isAncestorOf(info)
    assert not profiles.group.isAncestorOf(info)
    savedBottom = profiles.group.mapTo(tab, QPoint(0, profiles.group.height())).y()
    assert info.y() >= savedBottom
    assert info.geometry().bottom() <= tab.rect().bottom()
    layout = tab.layout()
    assert layout.itemAt(layout.count() - 1).widget() is info
    assert info.text() == "No Reference Clip Loaded"
    assert not info.font().italic()

    clip = toneClip(8.0)
    ref.setClip(clip, "My Voice", None)
    assert info.text() == "My Voice - 0:08"
    ref.clearClip()
    assert info.text() == "No Reference Clip Loaded"
    languageService.setLanguage("fr", persist=False)
    qtbot.wait(50)
    assert info.text() == "Aucun extrait de référence chargé"

    from voiceCloningStudio.ui.voiceCloning.voiceProfilesView import visibleRows

    listed = profiles.profileList
    assert listed.height() == visibleRows * profiles.rowHeight() + 2 * listed.frameWidth()
