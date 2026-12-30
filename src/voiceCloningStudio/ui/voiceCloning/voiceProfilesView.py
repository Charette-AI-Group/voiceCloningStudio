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

from voiceCloningStudio.models.voiceModels import AudioClip, ClipSaveState, VoiceProfile
from voiceCloningStudio.services import languageService
from voiceCloningStudio.services.backgroundTask import TaskTracker
from voiceCloningStudio.services.languageService import tr
from voiceCloningStudio.services.voiceCloning.audioFileService import formatDuration
from voiceCloningStudio.services.voiceCloning.playbackService import PlaybackService
from voiceCloningStudio.services.voiceCloning.voiceProfileService import (
    VoiceProfileError,
    VoiceProfileService,
)
from voiceCloningStudio.ui.voiceCloning.savedVoicePreviewView import SavedVoicePreviewView
from voiceCloningStudio.ui.widgets.reportingView import ReportingView

# The saved voices list shows this many rows; more scroll.
visibleRows = 5
# Space above and below a row's text. Some styles (Windows 11) pad rows to about
# twice the text height, which would make the list take much of the tab.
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
    # The voice before and after renaming; its folder may have moved.
    profileRenamed = Signal(object, object)
    profileDeleted = Signal(object)
    clipSaveChanged = Signal(object)

    def __init__(
        self,
        clipProvider: Callable[[], AudioClip | None],
        service: VoiceProfileService | None = None,
        parent: QWidget | None = None,
        previewPlayback: PlaybackService | None = None,
    ) -> None:
        super().__init__(parent)
        self.clipProvider = clipProvider
        self.service = service or VoiceProfileService()
        self.previewPlayback = previewPlayback
        self.isRefreshing = False
        # Set by the Voice tab: whether the current clip is a new one that may be saved.
        self.canSave: Callable[[], bool] | None = None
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
        self.profileList.currentItemChanged.connect(self.onSelectionChanged)
        self.previewView = SavedVoicePreviewView(self.selectedProfile, self.previewPlayback)
        self.previewView.statusMessage.connect(self.statusMessage)
        self.previewView.errorMessage.connect(self.errorMessage)
        self.profileList.itemDoubleClicked.connect(lambda _item: self.onUseClicked())
        self.useButton = QPushButton()
        self.useButton.clicked.connect(self.onUseClicked)
        self.saveButton = QPushButton()
        self.saveButton.setObjectName("saveVoiceButton")
        self.saveButton.clicked.connect(self.onSaveClicked)
        self.renameButton = QPushButton()
        self.renameButton.clicked.connect(self.onRenameClicked)
        self.deleteButton = QPushButton()
        self.deleteButton.clicked.connect(self.onDeleteClicked)

        # One narrow column beside the list keeps the window narrow enough for small screens.
        buttons = QVBoxLayout()
        for widget in (self.previewView, self.useButton, self.renameButton, self.deleteButton):
            buttons.addWidget(widget)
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
        self.previewView.retranslate()

    def onSelectionChanged(self, *_items: object) -> None:
        self.updateButtons()
        if not self.isRefreshing:
            self.previewView.onSelectionChanged()

    def onLanguageChanged(self, _language: str) -> None:
        self.retranslate()

    def selectedProfile(self) -> VoiceProfile | None:
        item = self.profileList.currentItem()
        return None if item is None else item.data(Qt.ItemDataRole.UserRole)

    def refreshProfiles(self, selectId: str | None = None) -> None:
        self.isRefreshing = True
        try:
            self.fillList(selectId)
        finally:
            self.isRefreshing = False
        self.previewView.onSelectionChanged()
        self.updateButtons()

    def fillList(self, selectId: str | None) -> None:
        self.profileList.clear()
        for profile in self.service.listProfiles():
            item = QListWidgetItem(f"{profile.name}  ({formatDuration(profile.durationSeconds)})")
            item.setData(Qt.ItemDataRole.UserRole, profile)
            self.profileList.addItem(item)
            if profile.profileId == selectId:
                self.profileList.setCurrentItem(item)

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
        if self.canSave is not None and not self.canSave():
            return
        name = self.askName(tr("saveProfileTitle"))
        if name is None:
            return

        def saved(profile: object) -> None:
            ok = isinstance(profile, VoiceProfile)
            self.clipSaveChanged.emit(ClipSaveState(clip, isSaving=False, isSaved=ok))
            self.onProfileSaved(profile)

        def failed(message: str) -> None:
            self.clipSaveChanged.emit(ClipSaveState(clip, isSaving=False, isSaved=False))
            self.reportError(tr("errorSaveProfileTitle"), message)

        self.clipSaveChanged.emit(ClipSaveState(clip, isSaving=True, isSaved=False))
        self.tasks.start(lambda: self.service.saveProfile(name, clip), saved, failed)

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
        self.profileRenamed.emit(profile, renamed)
        self.reportStatus(tr("profileRenamed", name=renamed.name))

    def onDeleteClicked(self) -> None:
        profile = self.selectedProfile()
        if profile is None:
            self.reportStatus(tr("selectProfileToDelete"))
            return
        if not self.confirmDelete(profile):
            return
        if self.previewView.previewId == profile.profileId:
            self.previewView.stop()
        try:
            self.service.deleteProfile(profile)
        except VoiceProfileError as error:
            self.reportError(tr("errorDeleteProfileTitle"), str(error))
            return
        self.refreshProfiles()
        self.profileDeleted.emit(profile)
        self.reportStatus(tr("profileDeleted", name=profile.name))

    def shutdown(self) -> None:
        self.previewView.shutdown()
        self.tasks.waitForAll()
