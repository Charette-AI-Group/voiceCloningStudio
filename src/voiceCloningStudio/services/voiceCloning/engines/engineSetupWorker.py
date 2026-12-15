"""Installing an engine on its own thread, with step progress for the window."""

from __future__ import annotations

import logging
import threading

from PySide6.QtCore import QObject, QThread, Signal

from voiceCloningStudio.services.voiceCloning.engines import engineSetup
from voiceCloningStudio.services.voiceCloning.engines.engineSetup import (
    Runner,
    SetupCallbacks,
    SetupCancelled,
)

logger = logging.getLogger(__name__)


class EngineSetupWorker(QThread):
    # (step number, number of steps, string-table key of the step)
    stepChanged = Signal(int, int, str)
    lineReceived = Signal(str)
    succeeded = Signal(str)
    failed = Signal(str)
    cancelled = Signal()

    def __init__(self, engineId: str, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.engineId = engineId
        self.cancelEvent = threading.Event()
        self.runner: Runner | None = None

    def requestCancel(self) -> None:
        self.cancelEvent.set()
        if self.runner is not None:
            self.runner.stop()

    def run(self) -> None:
        callbacks = SetupCallbacks(
            onStep=self.stepChanged.emit,
            onLine=self.lineReceived.emit,
            isCancelled=self.cancelEvent.is_set,
        )
        try:
            self.runner = Runner(self.engineId, callbacks)
            engineSetup.runSetup(self.engineId, callbacks, self.runner)
        except SetupCancelled:
            self.cancelled.emit()
            return
        except Exception as error:  # Reported to the user, with the log's location.
            logger.exception("Installing %s failed", self.engineId)
            self.failed.emit(str(error) or type(error).__name__)
            return
        self.succeeded.emit(self.engineId)
