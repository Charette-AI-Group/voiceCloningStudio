"""Valid, recognizable folder names for saved voices, and tracking folders that moved."""

from __future__ import annotations

import re
import threading
from dataclasses import dataclass
from pathlib import Path

maxFolderLength = 80  # UTF-16 units; leaves room for a numbered suffix
fallbackFolderName = "Voice"
forbidden = re.compile(r'[<>:"/\\|?*\x00-\x1f\x7f\ud800-\udfff]')
reservedNames = {
    "CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$",
    *(f"{prefix}{number}" for prefix in ("COM", "LPT")
      for number in ("0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "¹", "²", "³")),
}


def safeFolderName(name: str) -> str:
    """The voice name as a valid Windows folder name; accents and inner spaces stay."""
    clean = forbidden.sub("_", name).strip(" ")
    kept: list[str] = []
    length = 0
    for character in clean:
        size = 2 if ord(character) > 0xFFFF else 1
        if length + size > maxFolderLength:
            break
        kept.append(character)
        length += size
    clean = "".join(kept).rstrip(" .")
    if not clean:
        return fallbackFolderName
    device = clean.split(".", 1)[0].rstrip(" ").upper()
    if device in reservedNames:
        clean = "_" + clean
    return clean


@dataclass(frozen=True)
class VoiceChange:
    profileId: str
    oldPath: Path
    newPath: Path
    newName: str


lock = threading.RLock()
changes: list[VoiceChange] = []


def mark() -> int:
    """A point in time; later renames tell a background task where its voice went."""
    with lock:
        return len(changes)


def remember(change: VoiceChange) -> None:
    with lock:
        changes.append(change)


def followPath(path: Path, since: int) -> Path:
    """Follow moves after the given point, so a reused old name is not confused."""
    with lock:
        for change in changes[since:]:
            if path == change.oldPath:
                path = change.newPath
    return path


def followProfile(profileId: str, since: int) -> VoiceChange | None:
    with lock:
        for change in reversed(changes[since:]):
            if change.profileId == profileId:
                return change
    return None
