"""Help > App Website."""

from __future__ import annotations

from PySide6.QtGui import QAction
from PySide6.QtWidgets import QWidget

from voiceCloningStudio import appConfig
from voiceCloningStudio.services import websiteService
from voiceCloningStudio.services.languageService import tr
from voiceCloningStudio.ui.widgets.reportingView import ReportingView


class WebsiteView(ReportingView):
    """Owns the menu action; only the action itself is shown."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.hide()
        self.websiteAction = QAction(parent)
        self.websiteAction.triggered.connect(self.openWebsite)
        self.retranslate()

    def retranslate(self) -> None:
        self.websiteAction.setText(tr("actionWebsite"))

    def openWebsite(self) -> None:
        if websiteService.openWebsite():
            self.reportStatus(tr("websiteOpening"))
        else:
            self.reportError(tr("websiteTitle"), tr("websiteOpenFailed", url=appConfig.websiteUrl))
