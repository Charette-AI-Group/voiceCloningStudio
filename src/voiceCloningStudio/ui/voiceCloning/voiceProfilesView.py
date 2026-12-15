"""Saved voices: keep a reference clip under a name and pick it again later."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QEvent, QModelIndex, QPersistentModelIndex, QSize, Qt, Signal
from PySide6.QtGui import QFontMetrics
from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QVBoxLayout,
    QWidget,
)

from voiceCloningStudio.models.voiceModels import AudioClip, VoiceProfile
from voiceCloningStudio.services import languageService
from voiceCloningStudio.services.backgroundTask import TaskTracker
from voiceCloningStudio.services.languageService import tr
from voiceCloningStudio.services.voiceCloning.audioFileService import formatDuration
from voiceCloningStudio.services.voiceCloning.voiceProfileService import (
    VoiceProfileError,
    VoiceProfileService,
)
from voiceCloningStudio.ui.widgets.reportingView import ReportingView

# The saved voices list shows this many rows; more scroll.
visibleRows = 10
# Space above and below a row's text. Some styles (Windows 11) pad rows to about
# twice the text height, which would make ten rows take most of the tab.
rowPadding = 8


def compactRowHeight(metrics: QFontMetrics) -> int:
    return metrics.lineSpacing() + rowPadding


class CompactRowDelegate(QStyledItemDelegate):
    """Draws rows as the style does, but only one line of text plus padding tall."""

    def sizeHint(
        self, option: QStyleOptionViewItem, index: QModelIndex | QPersistentModelIndex
    ) -> QSize:
        size = super().sizeHint(option, index)
        return QSize(size.width(), compactRowHeight(option.fontMetrics))


class VoiceProfilesView(ReportingView):
    """List, save, rename, delete, and choose voice profiles."""

    profileChosen = Signal(object)
    profileRenamed = Signal(object)
    profileDeleted = Signal(object)

    def __init__(
        self,
        clipProvider: Callable[[], AudioClip | None],
        service: VoiceProfileService | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.clipProvider = clipProvider
        self.service = service or VoiceProfileService()
        self.tasks = TaskTracker(self)
        self.buildLayout()
        self.retranslate()
        self.refreshProfiles()
        languageService.notifier.languageChanged.connect(self.onLanguageChanged)

    def buildLayout(self) -> None:
        self.profileList = QListWidget()
        self.profileList.setObjectName("profileList")
        self.profileList.setUniformItemSizes(True)
        self.profileList.setItemDelegate(CompactRowDelegate(self.profileList))
        self.profileList.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.profileList.currentItemChanged.connect(lambda *_: self.updateButtons())
        self.profileList.itemDoubleClicked.connect(lambda _item: self.onUseClicked())
        self.useButton = QPushButton()
        self.useButton.clicked.connect(self.onUseClicked)
        self.saveButton = QPushButton()
        self.saveButton.clicked.connect(self.onSaveClicked)
        self.renameButton = QPushButton()
        self.renameButton.clicked.connect(self.onRenameClicked)
        self.deleteButton = QPushButton()
        self.deleteButton.clicked.connect(self.onDeleteClicked)

        # Buttons stacked beside the list keep the window narrow enough for small screens.
        buttons = QVBoxLayout()
        for button in (self.useButton, self.saveButton, self.renameButton, self.deleteButton):
            buttons.addWidget(button)
        buttons.addStretch(1)
        self.group = QGroupBox()
        groupLayout = QHBoxLayout(self.group)
        groupLayout.addWidget(self.profileList, 1)
        groupLayout.addLayout(buttons)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.group)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        self.fitListToRows()

    def rowHeight(self) -> int:
        return compactRowHeight(self.profileList.fontMetrics())

    def fitListToRows(self) -> None:
        """Exactly visibleRows rows tall; more saved voices scroll."""
        frame = 2 * self.profileList.frameWidth()
        self.profileList.setFixedHeight(visibleRows * self.rowHeight() + frame)

    def changeEvent(self, event: QEvent) -> None:
        # A theme or font change can change how tall a row is.
        changed = event.type() in (QEvent.Type.FontChange, QEvent.Type.StyleChange)
        if changed and hasattr(self, "profileList"):
            self.fitListToRows()
        super().changeEvent(event)

    def retranslate(self) -> None:
        self.group.setTitle(tr("groupVoiceProfiles"))
        self.useButton.setText(tr("buttonUseVoice"))
        self.saveButton.setText(tr("buttonSaveProfile"))
        self.renameButton.setText(tr("buttonRename"))
        self.deleteButton.setText(tr("buttonDelete"))

    def onLanguageChanged(self, _language: str) -> None:
        self.retranslate()

    def selectedProfile(self) -> VoiceProfile | None:
        item = self.profileList.currentItem()
        return None if item is None else item.data(Qt.ItemDataRole.UserRole)

    def refreshProfiles(self, selectId: str | None = None) -> None:
        self.profileList.clear()
        for profile in self.service.listProfiles():
            item = QListWidgetItem(f"{profile.name}  ({formatDuration(profile.durationSeconds)})")
            item.setData(Qt.ItemDataRole.UserRole, profile)
            self.profileList.addItem(item)
            if profile.profileId == selectId:
                self.profileList.setCurrentItem(item)
        self.updateButtons()

    def updateButtons(self) -> None:
        hasSelection = self.selectedProfile() is not None
        for button in (self.useButton, self.renameButton, self.deleteButton):
            button.setEnabled(hasSelection)

    def askName(self, title: str, text: str = "") -> str | None:
        name, accepted = QInputDialog.getText(self, title, tr("profileNameLabel"), text=text)
        return name if accepted else None

    def confirmDelete(self, profile: VoiceProfile) -> bool:
        answer = QMessageBox.question(
            self,
            tr("deleteProfileTitle"),
            tr("deleteProfileQuestion", name=profile.name),
        )
        return answer == QMessageBox.StandardButton.Yes

    def onUseClicked(self) -> None:
        profile = self.selectedProfile()
        if profile is None:
            self.reportStatus(tr("selectProfileFirst"))
            return
        self.profileChosen.emit(profile)

    def onSaveClicked(self) -> None:
        clip = self.clipProvider()
        if clip is None:
            self.reportStatus(tr("needClipToSave"))
            return
        name = self.askName(tr("saveProfileTitle"))
        if name is None:
            return
        self.tasks.start(
            lambda: self.service.saveProfile(name, clip),
            self.onProfileSaved,
            lambda message: self.reportError(tr("errorSaveProfileTitle"), message),
        )

    def onProfileSaved(self, profile: object) -> None:
        if not isinstance(profile, VoiceProfile):
            return
        self.refreshProfiles(selectId=profile.profileId)
        self.reportStatus(tr("profileSaved", name=profile.name))

    def onRenameClicked(self) -> None:
        profile = self.selectedProfile()
        if profile is None:
            self.reportStatus(tr("selectProfileToRename"))
            return
        name = self.askName(tr("renameProfileTitle"), profile.name)
        if name is None or name.strip() == profile.name:
            return
        try:
            renamed = self.service.renameProfile(profile, name)
        except VoiceProfileError as error:
            self.reportError(tr("errorRenameProfileTitle"), str(error))
            return
        self.refreshProfiles(selectId=renamed.profileId)
        self.profileRenamed.emit(renamed)
        self.reportStatus(tr("profileRenamed", name=renamed.name))

    def onDeleteClicked(self) -> None:
        profile = self.selectedProfile()
        if profile is None:
            self.reportStatus(tr("selectProfileToDelete"))
            return
        if not self.confirmDelete(profile):
            return
        try:
            self.service.deleteProfile(profile)
        except VoiceProfileError as error:
            self.reportError(tr("errorDeleteProfileTitle"), str(error))
            return
        self.refreshProfiles()
        self.profileDeleted.emit(profile)
        self.reportStatus(tr("profileDeleted", name=profile.name))

    def shutdown(self) -> None:
        self.tasks.waitForAll()
