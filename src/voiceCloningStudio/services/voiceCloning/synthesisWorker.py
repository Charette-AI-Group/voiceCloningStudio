"""Background thread for speech generation: the model can take minutes."""

from __future__ import annotations

import logging
import threading

from PySide6.QtCore import QObject, QThread, Signal

from voiceCloningStudio.models.voiceModels import DeviceInfo, SynthesisRequest
from voiceCloningStudio.services.voiceCloning.synthesisService import (
    SynthesisCallbacks,
    SynthesisCancelled,
    SynthesisService,
    describeFailure,
)

logger = logging.getLogger(__name__)


class SynthesisWorker(QThread):
    """Runs one synthesis; cancel takes effect between sentences."""

    statusChanged = Signal(str)
    # (sentences done, sentences in total)
    progressChanged = Signal(int, int)
    # The finished AudioClip.
    succeeded = Signal(object)
    # The whole failure message, for a dialog.
    failed = Signal(str)
    cancelled = Signal()

    def __init__(
        self,
        service: SynthesisService,
        request: SynthesisRequest,
        device: DeviceInfo,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self.service = service
        self.request = request
        self.device = device
        self.cancelEvent = threading.Event()

    def requestCancel(self) -> None:
        self.cancelEvent.set()

    def run(self) -> None:
        callbacks = SynthesisCallbacks(
            onStatus=self.statusChanged.emit,
            onProgress=self.progressChanged.emit,
            isCancelled=self.cancelEvent.is_set,
        )
        try:
            clip = self.service.synthesize(self.request, self.device, callbacks)
        except SynthesisCancelled:
            self.cancelled.emit()
            return
        except Exception as error:
            logger.exception("Speech generation failed")
            self.failed.emit(describeFailure(error))
            return
        self.succeeded.emit(clip)
