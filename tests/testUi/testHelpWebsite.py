"""Help > App Website opens the website; the manual stays a separate item."""

from __future__ import annotations

import pytest

from voiceCloningStudio import appConfig
from voiceCloningStudio.services import languageService
from voiceCloningStudio.ui.mainWindow import MainWindow

expectedUrl = "https://charette-ai-group.github.io/voiceCloningStudio/"


@pytest.fixture(autouse=True)
def noRealBrowser(monkeypatch) -> None:
    def blocked(url) -> bool:
        pytest.fail(f"A test tried to open a browser: {url.toString()}")

    monkeypatch.setattr("PySide6.QtGui.QDesktopServices.openUrl", blocked)
    monkeypatch.setattr(
        "voiceCloningStudio.services.websiteService.QDesktopServices.openUrl", blocked
    )


@pytest.fixture
def window(qtbot) -> MainWindow:
    mainWindow = MainWindow()
    qtbot.addWidget(mainWindow)
    return mainWindow


def mockBrowser(monkeypatch, result: bool = True) -> list[str]:
    opened: list[str] = []

    def openUrl(url) -> bool:
        opened.append(url.toString())
        return result

    monkeypatch.setattr(
        "voiceCloningStudio.services.websiteService.QDesktopServices.openUrl", openUrl
    )
    return opened


def testWebsiteItemIsRightBelowTheManual(window) -> None:
    actions = window.helpMenu.actions()
    index = actions.index(window.manualAction)
    assert actions[index + 1] is window.websiteAction
    assert window.websiteAction.text() == "App &Website"
    assert window.websiteAction.icon().isNull()
    assert window.websiteView.isHidden()


@pytest.mark.parametrize(
    ("language", "label", "status"),
    [
        (
            languageService.english,
            "App &Website",
            "The app's website is opening in your browser.",
        ),
        (
            languageService.french,
            "&Site Web de l'application",
            "Le site Web de l'application s'ouvre dans votre navigateur.",
        ),
    ],
)
def testWebsiteOpensInTheBrowser(window, monkeypatch, language, label, status) -> None:
    opened = mockBrowser(monkeypatch)
    languageService.setLanguage(language, persist=False)

    window.websiteAction.trigger()

    assert window.websiteAction.text() == label
    assert appConfig.websiteUrl == expectedUrl
    assert opened == [expectedUrl]
    assert window.statusBar().currentMessage() == status


@pytest.mark.parametrize("language", [languageService.english, languageService.french])
def testWebsiteThatCannotOpenShowsAnError(window, monkeypatch, qtbot, language) -> None:
    opened = mockBrowser(monkeypatch, result=False)
    shown: list[tuple[str, str]] = []
    monkeypatch.setattr(
        "voiceCloningStudio.ui.mainWindow.showError",
        lambda parent, title, text: shown.append((title, text)),
    )
    languageService.setLanguage(language, persist=False)

    with qtbot.waitSignal(window.websiteView.errorMessage, timeout=1000):
        window.websiteAction.trigger()

    assert opened == [expectedUrl]
    assert shown == [
        (
            languageService.tr("websiteTitle"),
            languageService.tr("websiteOpenFailed", url=expectedUrl),
        )
    ]
    assert expectedUrl in shown[0][1]


def testManualStillOpensTheLocalManual(window, monkeypatch, qtbot) -> None:
    opened = mockBrowser(monkeypatch)

    window.manualAction.trigger()
    qtbot.waitUntil(
        lambda: window.manualViewer is not None and window.manualViewer.isVisible(),
        timeout=3000,
    )

    assert appConfig.manualUrl == ""
    assert opened == []
    window.manualViewer.close()
