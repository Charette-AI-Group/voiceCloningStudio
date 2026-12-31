"""Installing an extra voice model: its environment, packages, and model files.

Every step can be run again: downloads resume where they stopped, uv skips
what is already installed, and model files resume in the Hugging Face cache.
A dropped connection (Starlink, Wi-Fi) is retried with a growing wait rather
than failing the whole install.

Run from a console too: setupEngine.cmd zonos (or several names at once).
"""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from voiceCloningStudio import appConfig
from voiceCloningStudio.models.voiceModels import SetupStep
from voiceCloningStudio.services.languageService import tr
from voiceCloningStudio.services.voiceCloning.engines import engineCatalog

logger = logging.getLogger(__name__)

commandAttempts = 5
downloadAttempts = 30
retryWaitSeconds = 10.0
chunkBytes = 1024 * 1024
downloadTimeoutSeconds = 60


class SetupError(Exception):
    """A step failed even after its retries."""


class SetupCancelled(Exception):
    """The user stopped the install. Not a failure."""


@dataclass
class SetupCallbacks:
    onStep: Callable[[int, int, str], None]
    onLine: Callable[[str], None]
    isCancelled: Callable[[], bool]


def logPath(engineId: str) -> Path:
    return appConfig.engineLogsDir / f"{engineId}-setup.log"


def findUv() -> str:
    """uv comes with the app's own environment (see pyproject.toml) or frozen bundle."""
    for candidate in (
        Path(sys.executable).parent / "uv.exe",
        Path(sys.executable).parent / "Scripts" / "uv.exe",
        appConfig.bundleDir / "uv.exe",
    ):
        if candidate.is_file():
            return str(candidate)
    found = shutil.which("uv")
    if found is None:
        raise SetupError(tr("setupNoUv"))
    return found


def setupEnvironment() -> dict[str, str]:
    environment = dict(os.environ)
    environment.update({
        "UV_CACHE_DIR": str(appConfig.engineCacheDir),
        "UV_LINK_MODE": "hardlink",
        "UV_PYTHON_INSTALL_DIR": str(appConfig.enginePythonDir),
        "UV_HTTP_TIMEOUT": "300",
        "UV_HTTP_RETRIES": "10",
        "PYTHONUNBUFFERED": "1",
        "HF_HUB_DISABLE_SYMLINKS_WARNING": "1",
        "HF_HUB_DISABLE_SYMLINKS": "1",
        "HF_HOME": str(appConfig.modelsDir),
        "HF_HUB_CACHE": str(appConfig.modelsDir),
        "HUGGINGFACE_HUB_CACHE": str(appConfig.modelsDir),
        # Plain HTTPS downloads pick up from the partial file after a dropped
        # connection; the Xet transfer could sit stalled on a dead connection.
        "HF_HUB_DISABLE_XET": "1",
        "HF_HUB_DOWNLOAD_TIMEOUT": "60",
        "HF_HUB_ETAG_TIMEOUT": "60",
    })
    return environment


def runSetup(engineId: str, callbacks: SetupCallbacks, runner: Runner | None = None) -> None:
    """Run every step; on success the engine counts as installed."""
    engineCatalog.syncWorkerScripts(engineId)
    steps = engineCatalog.setupSteps(engineId)
    run = runner or Runner(engineId, callbacks)
    marker = engineCatalog.installedMarker(engineId)
    marker.unlink(missing_ok=True)
    for index, step in enumerate(steps, start=1):
        if callbacks.isCancelled():
            raise SetupCancelled()
        callbacks.onStep(index, len(steps), step.labelKey)
        run.runStep(step)
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text(time.strftime("%Y-%m-%d %H:%M:%S"), encoding="utf-8")


class Runner:
    """Carries out setup steps for one engine, logging everything to its setup log."""

    def __init__(self, engineId: str, callbacks: SetupCallbacks) -> None:
        self.engineId = engineId
        self.callbacks = callbacks
        self.process: subprocess.Popen[str] | None = None
        appConfig.engineLogsDir.mkdir(parents=True, exist_ok=True)
        appConfig.engineDownloadsDir.mkdir(parents=True, exist_ok=True)

    def runStep(self, step: SetupStep) -> None:
        handlers = {
            "venv": self.makeEnvironment,
            "download": self.download,
            "pip": self.pipInstall,
            "extractMsi": self.extractMsi,
            "extractZip": self.extractZip,
            "prefetch": self.prefetch,
        }
        handler = handlers.get(step.kind)
        if handler is None:
            raise SetupError(f"Unknown setup step: {step.kind}")
        handler(step.arguments)

    def makeEnvironment(self, arguments: Sequence[str]) -> None:
        venv = engineCatalog.venvDir(self.engineId)
        command = [findUv(), "venv", "--allow-existing", "-p", arguments[0], str(venv)]
        self.runWithRetries(command)

    def pipInstall(self, arguments: Sequence[str]) -> None:
        downloads = appConfig.engineDownloadsDir.as_posix()
        requirements = [argument.replace("{downloads}", downloads) for argument in arguments]
        python = str(engineCatalog.venvPython(self.engineId))
        self.runWithRetries([findUv(), "pip", "install", "-p", python, *requirements])

    def extractMsi(self, arguments: Sequence[str]) -> None:
        msi = appConfig.engineDownloadsDir / arguments[0]
        target = engineCatalog.engineDir(self.engineId) / arguments[1]
        target.mkdir(parents=True, exist_ok=True)
        # An administrative image: unpacks the files, registers nothing.
        self.runWithRetries(["msiexec", "/a", str(msi), "/qn", f"TARGETDIR={target}"])

    def extractZip(self, arguments: Sequence[str]) -> None:
        archive = appConfig.engineDownloadsDir / arguments[0]
        target = engineCatalog.engineDir(self.engineId) / arguments[1]
        self.log(f"Unpacking {archive.name} into {target}")
        try:
            with zipfile.ZipFile(archive) as bundle:
                bundle.extractall(target)
        except zipfile.BadZipFile as error:
            archive.unlink(missing_ok=True)  # Downloaded again next time.
            raise SetupError(tr("setupStepFailed", log=logPath(self.engineId))) from error

    def prefetch(self, _arguments: Sequence[str]) -> None:
        python = str(engineCatalog.venvPython(self.engineId))
        script = str(engineCatalog.workerScript(self.engineId))
        self.runWithRetries([python, "-u", script, "--prefetch"])

    def download(self, arguments: Sequence[str]) -> None:
        url, fileName = arguments[0], arguments[1]
        target = appConfig.engineDownloadsDir / fileName
        if target.is_file():
            return
        for attempt in range(1, downloadAttempts + 1):
            self.checkCancelled()
            try:
                resumeDownload(url, target, self.callbacks)
                return
            except (OSError, ValueError) as error:
                self.log(f"Download interrupted ({error}); retry {attempt} of {downloadAttempts}.")
                self.wait(attempt)
        raise SetupError(tr("setupDownloadFailed", name=fileName))

    def runWithRetries(self, command: list[str]) -> None:
        for attempt in range(1, commandAttempts + 1):
            self.checkCancelled()
            exitCode = self.runCommand(command)
            if exitCode == 0:
                return
            self.log(f"Exit code {exitCode}; retry {attempt} of {commandAttempts}.")
            self.wait(attempt)
        raise SetupError(tr("setupStepFailed", log=logPath(self.engineId)))

    def runCommand(self, command: list[str]) -> int:
        self.log("> " + " ".join(command))
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        self.process = subprocess.Popen(
            command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            encoding="utf-8", errors="replace", env=setupEnvironment(), creationflags=flags,
        )
        assert self.process.stdout is not None
        for line in self.process.stdout:
            self.log(line.rstrip())
        exitCode = self.process.wait()
        self.process = None
        self.checkCancelled()
        return exitCode

    def log(self, line: str) -> None:
        with logPath(self.engineId).open("a", encoding="utf-8") as logFile:
            logFile.write(line + "\n")
        self.callbacks.onLine(line)

    def wait(self, attempt: int) -> None:
        deadline = time.monotonic() + min(120.0, retryWaitSeconds * attempt)
        while time.monotonic() < deadline:
            self.checkCancelled()
            time.sleep(0.5)

    def checkCancelled(self) -> None:
        if self.callbacks.isCancelled():
            raise SetupCancelled()

    def stop(self) -> None:
        """Called from another thread when the user cancels or the app closes."""
        process = self.process
        if process is not None and process.poll() is None:
            process.kill()


def resumeDownload(url: str, target: Path, callbacks: SetupCallbacks) -> None:
    """Download to target.part, continuing from its current size; rename when whole."""
    partial = target.with_name(target.name + ".part")
    have = partial.stat().st_size if partial.exists() else 0
    request = urllib.request.Request(url, headers={"User-Agent": appConfig.appName})
    if have:
        request.add_header("Range", f"bytes={have}-")
    with urllib.request.urlopen(request, timeout=downloadTimeoutSeconds) as response:
        if have and response.status != 206:
            have = 0  # The server ignored the range; start over.
        total = have + int(response.headers.get("Content-Length") or 0)
        with partial.open("ab" if have else "wb") as output:
            lastReport = 0.0
            while chunk := response.read(chunkBytes):
                output.write(chunk)
                have += len(chunk)
                if callbacks.isCancelled():
                    raise SetupCancelled()
                if time.monotonic() - lastReport > 2:
                    lastReport = time.monotonic()
                    callbacks.onLine(f"{target.name}: {have // 2**20} / {total // 2**20} MB")
    if total and have < total:
        raise ValueError(f"only {have} of {total} bytes arrived")
    partial.replace(target)


def main(arguments: list[str]) -> int:
    """Console use: install the engines named on the command line."""
    logging.basicConfig(level=logging.INFO)
    for engineId in arguments:
        callbacks = SetupCallbacks(
            onStep=lambda index, total, key: print(f"[{index}/{total}] {tr(key)}", flush=True),
            onLine=lambda line: print("   ", line, flush=True),
            isCancelled=lambda: False,
        )
        try:
            runSetup(engineId, callbacks)
        except (SetupError, KeyError) as error:
            print(f"{engineId}: {error}", flush=True)
            return 1
        name = engineCatalog.findEngine(engineId).displayName
        print(tr("setupFinished", name=name), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
