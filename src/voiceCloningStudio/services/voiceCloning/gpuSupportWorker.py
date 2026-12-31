"""Installing CUDA PyTorch GPU support on a background thread."""

from __future__ import annotations

import logging
import threading

from PySide6.QtCore import QObject, QThread, Signal

from voiceCloningStudio.services.voiceCloning import gpuSupportService
from voiceCloningStudio.services.voiceCloning.engines.engineSetup import (
    Runner,
    SetupCallbacks,
    SetupCancelled,
)

logger = logging.getLogger(__name__)


class GpuSupportWorker(QThread):
    # (step number, total steps, string-table key of the step)
    stepChanged = Signal(int, int, str)
    lineReceived = Signal(str)
    succeeded = Signal()
    failed = Signal(str)
    cancelled = Signal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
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
            self.runner = Runner(gpuSupportService.gpuSupportEngineId, callbacks)
            gpuSupportService.installGpuSupport(callbacks, self.runner)
        except SetupCancelled:
            self.cancelled.emit()
            return
        except Exception as error:
            logger.exception("Installing GPU support failed")
            self.failed.emit(str(error) or type(error).__name__)
            return
        self.succeeded.emit()
