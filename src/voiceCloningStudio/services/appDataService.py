"""The App Data folder in Documents: the app's settings and log.

Earlier versions kept them in %APPDATA%/Voice Cloning Studio. They are copied
once, when the new folder is first made; the old files are left as they were.
This must run before anything reads a setting or opens the log.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from voiceCloningStudio import appConfig

# In the Documents folder only while the one-time copy is not finished.
unfinishedCopyName = ".copyingOldSettings"


def prepareAppData() -> list[Path]:
    """Create the App Data folder and return the old files copied into it.

    Raises OSError when Documents cannot be used; there is no other place to
    fall back to, so the caller has to say so.
    """
    unfinishedCopy = appConfig.studioDir / unfinishedCopyName
    if not appConfig.appDataDir.exists():
        # Marked before the folder exists, so an interrupted copy is retried.
        appConfig.studioDir.mkdir(parents=True, exist_ok=True)
        unfinishedCopy.touch()
    appConfig.appDataDir.mkdir(parents=True, exist_ok=True)
    if not unfinishedCopy.exists():
        return []
    copied = [copyOnce(source) for source in oldFiles()]
    unfinishedCopy.unlink()
    return [path for path in copied if path is not None]


def oldFiles() -> list[Path]:
    """The earlier settings file, log, and rotated log copies that exist."""
    folder = appConfig.legacyAppDataDir
    if not folder.is_dir():
        return []
    candidates = [folder / appConfig.settingsFile.name]
    candidates += sorted(folder.glob(appConfig.logFile.name + "*"))
    return [path for path in candidates if path.is_file()]


def copyOnce(source: Path) -> Path | None:
    """Copy one file into App Data unless it is already there."""
    destination = appConfig.appDataDir / source.name
    if destination.exists():
        return None
    # Under another name first, so half a file is never taken for the real one.
    partial = destination.with_name(destination.name + ".copying")
    shutil.copy2(source, partial)
    partial.replace(destination)
    return destination
