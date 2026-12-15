"""Saving reference voices under names the user picks.

Each profile is a folder under appConfig.voicesDir holding reference.wav and
profile.json. The folder name is a random id, so names can contain anything
and renaming never moves files.
"""

from __future__ import annotations

import dataclasses
import datetime
import json
import logging
import shutil
import uuid
from pathlib import Path

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.voiceModels import AudioClip, VoiceProfile
from voiceCloningStudio.services.voiceCloning import audioFileService

logger = logging.getLogger(__name__)

profileFileName = "profile.json"
audioFileName = "reference.wav"
maxNameLength = 60


class VoiceProfileError(Exception):
    """A profile operation refused, with the reason in plain words."""


class VoiceProfileService:
    def __init__(self, rootDir: Path | None = None) -> None:
        self.explicitRootDir = rootDir

    @property
    def rootDir(self) -> Path:
        # Read late so a redirected appConfig.voicesDir (tests) is honoured.
        return self.explicitRootDir or appConfig.voicesDir

    def listProfiles(self) -> list[VoiceProfile]:
        if not self.rootDir.is_dir():
            return []
        profiles = [self.readProfile(folder) for folder in self.rootDir.iterdir()]
        found = [profile for profile in profiles if profile is not None]
        return sorted(found, key=lambda profile: profile.name.casefold())

    def readProfile(self, folder: Path) -> VoiceProfile | None:
        metaPath = folder / profileFileName
        audioPath = folder / audioFileName
        if not (metaPath.is_file() and audioPath.is_file()):
            return None
        try:
            data = json.loads(metaPath.read_text(encoding="utf-8"))
            return VoiceProfile(
                profileId=folder.name,
                name=str(data["name"]),
                audioPath=audioPath,
                createdAt=str(data.get("createdAt", "")),
                durationSeconds=float(data.get("durationSeconds", 0.0)),
            )
        except (OSError, ValueError, KeyError, TypeError) as error:
            logger.warning("Skipping unreadable voice profile %s: %s", folder, error)
            return None

    def saveProfile(self, name: str, clip: AudioClip) -> VoiceProfile:
        cleanName = self.validateName(name)
        if clip.durationSeconds <= 0:
            raise VoiceProfileError("There is no audio to save. Load or record a clip first.")
        folder = self.rootDir / uuid.uuid4().hex
        createdAt = datetime.datetime.now().isoformat(timespec="seconds")
        try:
            audioFileService.saveWav(clip, folder / audioFileName)
            self.writeMeta(folder, cleanName, createdAt, clip.durationSeconds)
        except (OSError, audioFileService.AudioFileError) as error:
            shutil.rmtree(folder, ignore_errors=True)
            raise VoiceProfileError(f"Could not save the voice profile.\n\n{error}") from error
        return VoiceProfile(folder.name, cleanName, folder / audioFileName, createdAt,
                            clip.durationSeconds)

    def renameProfile(self, profile: VoiceProfile, newName: str) -> VoiceProfile:
        cleanName = self.validateName(newName, ignoreId=profile.profileId)
        try:
            self.writeMeta(profile.audioPath.parent, cleanName, profile.createdAt,
                           profile.durationSeconds)
        except OSError as error:
            raise VoiceProfileError(f"Could not rename the voice profile.\n\n{error}") from error
        return dataclasses.replace(profile, name=cleanName)

    def deleteProfile(self, profile: VoiceProfile) -> None:
        folder = profile.audioPath.parent
        # Never delete anything outside the voices folder, whatever the profile says.
        if folder.parent.resolve() != self.rootDir.resolve():
            raise VoiceProfileError(
                f"Refusing to delete a folder outside the voices folder:\n{folder}"
            )
        try:
            shutil.rmtree(folder)
        except OSError as error:
            raise VoiceProfileError(f"Could not delete the voice profile.\n\n{error}") from error

    def validateName(self, name: str, ignoreId: str | None = None) -> str:
        cleanName = " ".join(name.split())
        if not cleanName:
            raise VoiceProfileError("Give the voice profile a name.")
        if len(cleanName) > maxNameLength:
            raise VoiceProfileError(f"Keep the name to {maxNameLength} characters or fewer.")
        for profile in self.listProfiles():
            if profile.profileId != ignoreId and profile.name.casefold() == cleanName.casefold():
                raise VoiceProfileError(
                    f'A voice profile named "{cleanName}" already exists. Choose another name.'
                )
        return cleanName

    def writeMeta(self, folder: Path, name: str, createdAt: str, durationSeconds: float) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        data = {"name": name, "createdAt": createdAt, "durationSeconds": durationSeconds}
        (folder / profileFileName).write_text(json.dumps(data, indent=2), encoding="utf-8")
