"""The app's folder in Documents, and moving earlier files into it.

Documents/Voice Cloning Studio holds:
  voices/   saved voices
  working/  the current reference clip and sentence files
  Models/   the voice models (the Hugging Face cache)
  App Data/ settings and the log (see appDataService)

Earlier versions kept saved voices and working files in %APPDATA%, and the
models in the default Hugging Face cache. They are copied, never moved, so
the old places stay as they were and other apps keep their models.

Saved voices and working files are copied only once, when the voices folder is
first created, so a voice deleted in the app stays deleted.
"""

from __future__ import annotations

import logging
import shutil
from pathlib import Path

from voiceCloningStudio import appConfig
from voiceCloningStudio.services import appDataService

logger = logging.getLogger(__name__)

modelFolderPrefix = "models--"
# In the Documents folder only while the one-time copy from %APPDATA% is not finished.
unfinishedCopyName = ".copyingEarlierFiles"


def prepareStudioFolders() -> None:
    """Create the folders, copy earlier files once, and copy models that are missing."""
    appDataService.prepareAppData()
    unfinishedCopy = appConfig.studioDir / unfinishedCopyName
    if not appConfig.voicesDir.exists():
        # Marked before the voices folder exists, so an interrupted copy is retried.
        appConfig.studioDir.mkdir(parents=True, exist_ok=True)
        unfinishedCopy.touch()
    for folder in (appConfig.studioDir, appConfig.voicesDir, appConfig.workingDir,
                   appConfig.modelsDir):
        folder.mkdir(parents=True, exist_ok=True)
    if unfinishedCopy.exists():
        copyEarlierFiles(unfinishedCopy)
    copyModels(appConfig.workbenchModelsDir, appConfig.modelsDir)
    copyModels(appConfig.defaultHubCacheDir, appConfig.modelsDir)
    copyMissingRefs(appConfig.workbenchModelsDir, appConfig.modelsDir)
    copyMissingRefs(appConfig.defaultHubCacheDir, appConfig.modelsDir)
    repairSnapshots(appConfig.modelsDir)


def copyEarlierFiles(unfinishedCopy: Path) -> None:
    """Saved voices and working files from %APPDATA%; the mark stays if any copy fails."""
    voicesCopied = copyFolderContents(appConfig.legacyVoicesDir, appConfig.voicesDir)
    workingCopied = copyFolderContents(appConfig.legacyWorkingDir, appConfig.workingDir)
    if voicesCopied and workingCopied:
        unfinishedCopy.unlink()


def copyFolderContents(source: Path, target: Path) -> bool:
    """Copy each item of source that target does not have yet; False if one failed."""
    if not source.is_dir() or source.resolve() == target.resolve():
        return True
    allCopied = True
    for item in source.iterdir():
        destination = target / item.name
        if destination.exists():
            continue
        try:
            if item.is_dir():
                shutil.copytree(item, destination)
            else:
                shutil.copy2(item, destination)
            logger.info("Copied %s to %s", item, destination)
        except OSError:
            logger.exception("Could not copy %s to %s", item, destination)
            # Half a copy would be taken for a finished one at the next start.
            removePartialCopy(destination)
            allCopied = False
    return allCopied


def removePartialCopy(destination: Path) -> None:
    """Remove what a failed copy left; destination did not exist before it."""
    if destination.is_dir():
        shutil.rmtree(destination, ignore_errors=True)
    else:
        destination.unlink(missing_ok=True)


def copyModels(source: Path, target: Path) -> None:
    """Copy each model folder of a Hugging Face cache that target does not have."""
    if not source.is_dir() or source.resolve() == target.resolve():
        return
    for item in sorted(source.iterdir()):
        if not item.is_dir() or not item.name.startswith(modelFolderPrefix):
            continue
        destination = target / item.name
        if destination.exists():
            continue
        partial = target / (item.name + ".copying")
        try:
            shutil.rmtree(partial, ignore_errors=True)
            shutil.copytree(item, partial)
            partial.rename(destination)
            logger.info("Copied model %s to %s", item.name, target)
        except OSError:
            logger.exception("Could not copy model %s to %s", item, target)
            shutil.rmtree(partial, ignore_errors=True)


def copyMissingRefs(source: Path, target: Path) -> None:
    """Give a copied model its refs folder when the copy has none.

    Offline, huggingface_hub finds revision "main" through refs/main. A model
    folder saved without refs (a manual download) cannot be opened offline.
    """
    if not source.is_dir() or not target.is_dir() or source.resolve() == target.resolve():
        return
    for repo in sorted(target.iterdir()):
        if not repo.is_dir() or not repo.name.startswith(modelFolderPrefix):
            continue
        sourceRefs = source / repo.name / "refs"
        if (repo / "refs").exists() or not sourceRefs.is_dir():
            continue
        try:
            shutil.copytree(sourceRefs, repo / "refs")
            logger.info("Copied the refs of %s from %s", repo.name, source)
        except OSError:
            logger.exception("Could not copy the refs of %s", repo.name)


def repairSnapshots(modelsDir: Path) -> None:
    """Finish snapshots whose files stayed in blobs after a failed symlink.

    A download that failed on a symlink leaves the file in blobs and nothing
    in the snapshot. The blob is named by its hash, so a missing snapshot file
    is matched by the hash recorded in the repository tree kept by the cache.
    """
    if not modelsDir.is_dir():
        return
    for repo in modelsDir.iterdir():
        if repo.is_dir() and repo.name.startswith(modelFolderPrefix):
            try:
                repairRepo(repo)
            except OSError:
                logger.exception("Could not check %s", repo)


def repairRepo(repo: Path) -> None:
    blobs = repo / "blobs"
    snapshots = repo / "snapshots"
    if not blobs.is_dir() or not snapshots.is_dir():
        return
    for snapshot in snapshots.iterdir():
        tree = readTree(repo / "trees" / f"{snapshot.name}.json")
        for relative, blobName in tree.items():
            target = snapshot / relative
            blob = blobs / blobName
            if not target.exists() and blob.is_file():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(blob, target)
                logger.info("Restored %s from %s", target, blob.name)


def readTree(treeFile: Path) -> dict[str, str]:
    """File name -> blob name, from a cached repository tree."""
    import json

    if not treeFile.is_file():
        return {}
    try:
        data = json.loads(treeFile.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    files = data.get("files", {})
    return {
        name: info["blob_id"]
        for name, info in files.items()
        if isinstance(info, dict) and "blob_id" in info
    }
