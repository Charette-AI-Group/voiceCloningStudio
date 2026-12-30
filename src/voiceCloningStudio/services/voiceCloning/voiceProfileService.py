"""Saving reference voices under names the user picks.

Each profile is a folder under appConfig.voicesDir holding reference.wav and
profile.json. The folder has the voice's name, made valid for Windows; the
permanent id and the exact name shown in the app are in profile.json.
"""

from __future__ import annotations

import dataclasses
import datetime
import json
import logging
import os
import shutil
import threading
import uuid
from collections.abc import Iterator
from pathlib import Path

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.voiceModels import AudioClip, VoiceProfile
from voiceCloningStudio.services.languageService import tr
from voiceCloningStudio.services.voiceCloning import audioFileService, voiceFolderService

logger = logging.getLogger(__name__)

profileFileName = "profile.json"
audioFileName = "reference.wav"
maxNameLength = 60

# Saving runs in the background while renaming and listing run on the interface thread.
storageLock = threading.RLock()


def storedId(folder: Path) -> str | None:
    """The id of a voice folder, for recognizing a voice after its folder moved."""
    try:
        data = json.loads((folder / profileFileName).read_text(encoding="utf-8"))
        if isinstance(data, dict) and "name" in data:
            stored = data.get("id")
            return stored if isinstance(stored, str) and stored else folder.name
    except (OSError, ValueError):
        pass
    return None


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
        with storageLock:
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
            stored = data.get("id")
            return VoiceProfile(
                profileId=stored if isinstance(stored, str) and stored else folder.name,
                name=str(data["name"]),
                audioPath=audioPath,
                createdAt=str(data.get("createdAt", "")),
                durationSeconds=float(data.get("durationSeconds", 0.0)),
            )
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            logger.warning("Skipping unreadable voice profile %s: %s", folder, error)
            return None

    def folderCandidates(self, name: str) -> Iterator[Path]:
        base = voiceFolderService.safeFolderName(name)
        yield self.rootDir / base
        number = 2
        while True:
            yield self.rootDir / f"{base} ({number})"
            number += 1

    def folderFor(self, name: str, current: Path | None = None) -> Path:
        """The first free folder for this name, allowing the voice's own folder."""
        existing: dict[str, str] = {}
        if self.rootDir.is_dir():
            existing = {item.name.casefold(): item.name for item in self.rootDir.iterdir()}
        for candidate in self.folderCandidates(name):
            owner = existing.get(candidate.name.casefold())
            if owner is None:
                if not os.path.lexists(candidate):
                    return candidate
            elif current is not None and owner == current.name:
                return candidate
        raise AssertionError("unreachable")

    def saveProfile(self, name: str, clip: AudioClip) -> VoiceProfile:
        with storageLock:
            cleanName = self.validateName(name)
            if clip.durationSeconds <= 0:
                raise VoiceProfileError(tr("profileNoAudio"))
            profileId = uuid.uuid4().hex
            createdAt = datetime.datetime.now().isoformat(timespec="seconds")
            try:
                self.rootDir.mkdir(parents=True, exist_ok=True)
                folder = self.folderFor(cleanName)
                folder.mkdir()  # Fails rather than using a folder that already exists.
            except OSError as error:
                raise VoiceProfileError(tr("profileSaveFailed", detail=error)) from error
            try:
                audioFileService.saveWav(clip, folder / audioFileName)
                self.writeMeta(folder, cleanName, createdAt, clip.durationSeconds, profileId)
            except (OSError, audioFileService.AudioFileError) as error:
                shutil.rmtree(folder, ignore_errors=True)
                raise VoiceProfileError(tr("profileSaveFailed", detail=error)) from error
            return VoiceProfile(profileId, cleanName, folder / audioFileName, createdAt,
                                clip.durationSeconds)

    def folderOf(self, profile: VoiceProfile) -> Path:
        """Where the voice is now; a listed profile may be older than a folder move."""
        folder = profile.audioPath.parent
        if storedId(folder) == profile.profileId:
            return folder
        for current in self.listProfiles():
            if current.profileId == profile.profileId:
                return current.audioPath.parent
        return folder

    def renameProfile(self, profile: VoiceProfile, newName: str) -> VoiceProfile:
        with storageLock:
            cleanName = self.validateName(newName, ignoreId=profile.profileId)
            folder = self.folderOf(profile)
            if folder.parent.resolve() != self.rootDir.resolve():
                raise VoiceProfileError(tr("profileOutside", path=folder))
            try:
                self.writeMeta(folder, cleanName, profile.createdAt, profile.durationSeconds,
                               profile.profileId)
            except (OSError, ValueError) as error:
                raise VoiceProfileError(tr("profileRenameFailed", detail=error)) from error
            moved = self.moveFolder(folder, cleanName, profile.profileId)
            if moved == folder:
                voiceFolderService.remember(voiceFolderService.VoiceChange(
                    profile.profileId, folder / audioFileName, folder / audioFileName,
                    cleanName))
            return dataclasses.replace(profile, name=cleanName, audioPath=moved / audioFileName)

    def moveFolder(self, folder: Path, name: str, profileId: str) -> Path:
        """Rename the folder, or keep the old one if Windows cannot move it now."""
        try:
            if folder.is_symlink() or folder.is_junction():
                raise OSError("The voice folder is a link")
            target = self.folderFor(name, current=folder)
            if target.name == folder.name:
                return folder
            if target.name.casefold() != folder.name.casefold() and os.path.lexists(target):
                raise FileExistsError(str(target))
            folder.rename(target)
        except OSError:
            logger.warning("Could not rename voice folder %s; keeping it", folder, exc_info=True)
            return folder
        voiceFolderService.remember(voiceFolderService.VoiceChange(
            profileId, folder / audioFileName, target / audioFileName, name))
        return target

    def migrateFolders(self) -> None:
        """Give saved voices readable folder names. Failures are tried again next start."""
        unfinishedCopy = appConfig.studioDir / ".copyingEarlierFiles"
        if self.rootDir == appConfig.voicesDir and unfinishedCopy.exists():
            logger.info("Voice folders will be renamed after the earlier files finish copying")
            return
        with storageLock:
            try:
                profiles = sorted(self.listProfiles(), key=lambda p: (p.createdAt, p.name))
            except OSError:
                logger.warning("Could not list voice folders to rename them", exc_info=True)
                return
            for profile in profiles:
                folder = profile.audioPath.parent
                try:
                    if folder.parent.resolve() != self.rootDir.resolve():
                        continue
                    data = json.loads((folder / profileFileName).read_text(encoding="utf-8"))
                    target = self.folderFor(profile.name, current=folder)
                    if data.get("id") == profile.profileId and target.name == folder.name:
                        continue
                    if folder.is_symlink() or folder.is_junction():
                        continue
                    if data.get("id") != profile.profileId:
                        self.writeMeta(folder, profile.name, profile.createdAt,
                                       profile.durationSeconds, profile.profileId)
                    if target.name != folder.name:
                        moved = self.moveFolder(folder, profile.name, profile.profileId)
                        if moved != folder:
                            logger.info("Renamed voice folder %s to %s", folder.name, moved.name)
                except (OSError, ValueError, TypeError, AttributeError):
                    logger.warning("Could not update voice folder %s", folder, exc_info=True)

    def deleteProfile(self, profile: VoiceProfile) -> None:
        with storageLock:
            folder = profile.audioPath.parent
            # Never delete anything outside the voices folder, whatever the profile says.
            if folder.parent.resolve() != self.rootDir.resolve():
                raise VoiceProfileError(tr("profileOutside", path=folder))
            folder = self.folderOf(profile)
            if folder.parent.resolve() != self.rootDir.resolve():
                raise VoiceProfileError(tr("profileOutside", path=folder))
            try:
                shutil.rmtree(folder)
            except OSError as error:
                raise VoiceProfileError(tr("profileDeleteFailed", detail=error)) from error

    def validateName(self, name: str, ignoreId: str | None = None) -> str:
        cleanName = " ".join(name.split())
        if not cleanName:
            raise VoiceProfileError(tr("profileNameEmpty"))
        if len(cleanName) > maxNameLength:
            raise VoiceProfileError(tr("profileNameTooLong", max=maxNameLength))
        for profile in self.listProfiles():
            if profile.profileId != ignoreId and profile.name.casefold() == cleanName.casefold():
                raise VoiceProfileError(tr("profileNameTaken", name=cleanName))
        return cleanName

    def writeMeta(
        self, folder: Path, name: str, createdAt: str, durationSeconds: float,
        profileId: str | None = None,
    ) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        metaPath = folder / profileFileName
        data: dict[str, object] = {}
        if metaPath.is_file():
            previous = json.loads(metaPath.read_text(encoding="utf-8"))
            if not isinstance(previous, dict):
                raise ValueError(f"Unreadable voice profile: {metaPath}")
            data.update(previous)
        data.update({
            "id": profileId or data.get("id") or folder.name,
            "name": name,
            "createdAt": createdAt,
            "durationSeconds": durationSeconds,
        })
        temporary = folder / (profileFileName + ".tmp")
        try:
            temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
            os.replace(temporary, metaPath)
        except OSError:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
            raise
