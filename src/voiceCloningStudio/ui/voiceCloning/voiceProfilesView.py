"""Saved voices: keep a reference clip under a name and pick it again later."""

from __future__ import annotations

from collections.abc import Callable
from functools import partial

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from voiceCloningStudio.models.voiceModels import AudioClip, VoiceProfile
from voiceCloningStudio.services.backgroundTask import TaskTracker
from voiceCloningStudio.services.voiceCloning.audioFileService import formatDuration
from voiceCloningStudio.services.voiceCloning.voiceProfileService import (
    VoiceProfileError,
    VoiceProfileService,
)
from voiceCloningStudio.ui.widgets.reportingView import ReportingView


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
        self.refreshProfiles()

    def buildLayout(self) -> None:
        self.profileList = QListWidget()
        self.profileList.setObjectName("profileList")
        self.profileList.currentItemChanged.connect(lambda *_: self.updateButtons())
        self.profileList.itemDoubleClicked.connect(lambda _item: self.onUseClicked())
        self.useButton = QPushButton("Use Selected Voice")
        self.useButton.clicked.connect(self.onUseClicked)
        self.saveButton = QPushButton("Save Clip As Profile...")
        self.saveButton.clicked.connect(self.onSaveClicked)
        self.renameButton = QPushButton("Rename...")
        self.renameButton.clicked.connect(self.onRenameClicked)
        self.deleteButton = QPushButton("Delete")
        self.deleteButton.clicked.connect(self.onDeleteClicked)

        # Buttons stacked beside the list keep the window narrow enough for small screens.
        buttons = QVBoxLayout()
        for button in (self.useButton, self.saveButton, self.renameButton, self.deleteButton):
            buttons.addWidget(button)
        buttons.addStretch(1)
        group = QGroupBox("Voice Profiles")
        groupLayout = QHBoxLayout(group)
        groupLayout.addWidget(self.profileList, 1)
        groupLayout.addLayout(buttons)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(group)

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
        name, accepted = QInputDialog.getText(self, title, "Profile Name:", text=text)
        return name if accepted else None

    def confirmDelete(self, profile: VoiceProfile) -> bool:
        answer = QMessageBox.question(
            self,
            "Delete Voice Profile",
            f'Delete the voice profile "{profile.name}"? This cannot be undone.',
        )
        return answer == QMessageBox.StandardButton.Yes

    def onUseClicked(self) -> None:
        profile = self.selectedProfile()
        if profile is None:
            self.reportStatus("Select a voice profile first.")
            return
        self.profileChosen.emit(profile)

    def onSaveClicked(self) -> None:
        clip = self.clipProvider()
        if clip is None:
            self.reportStatus("Load or record a reference clip first, then save it as a profile.")
            return
        name = self.askName("Save Voice Profile")
        if name is None:
            return
        self.tasks.start(
            lambda: self.service.saveProfile(name, clip),
            self.onProfileSaved,
            partial(self.reportError, "Could Not Save Voice Profile"),
        )

    def onProfileSaved(self, profile: object) -> None:
        if not isinstance(profile, VoiceProfile):
            return
        self.refreshProfiles(selectId=profile.profileId)
        self.reportStatus(f'Saved voice profile "{profile.name}".')

    def onRenameClicked(self) -> None:
        profile = self.selectedProfile()
        if profile is None:
            self.reportStatus("Select a voice profile to rename.")
            return
        name = self.askName("Rename Voice Profile", profile.name)
        if name is None or name.strip() == profile.name:
            return
        try:
            renamed = self.service.renameProfile(profile, name)
        except VoiceProfileError as error:
            self.reportError("Could Not Rename Voice Profile", str(error))
            return
        self.refreshProfiles(selectId=renamed.profileId)
        self.profileRenamed.emit(renamed)
        self.reportStatus(f'Renamed the voice profile to "{renamed.name}".')

    def onDeleteClicked(self) -> None:
        profile = self.selectedProfile()
        if profile is None:
            self.reportStatus("Select a voice profile to delete.")
            return
        if not self.confirmDelete(profile):
            return
        try:
            self.service.deleteProfile(profile)
        except VoiceProfileError as error:
            self.reportError("Could Not Delete Voice Profile", str(error))
            return
        self.refreshProfiles()
        self.profileDeleted.emit(profile)
        self.reportStatus(f'Deleted the voice profile "{profile.name}".')

    def shutdown(self) -> None:
        self.tasks.waitForAll()
