"""Running a short job off the interface thread and hearing back on it.

For file reads and writes, decoding, and the first torch import: anything that
could stall a click. Long jobs with progress get a worker of their own.
"""

from __future__ import annotations

import logging
from collections.abc import Callable

from PySide6.QtCore import QObject, QThread, Signal

logger = logging.getLogger(__name__)


class BackgroundTask(QThread):
    """Calls one function on its own thread and emits the result or the failure."""

    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(self, function: Callable[[], object], parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.function = function

    def run(self) -> None:
        try:
            result = self.function()
        except Exception as error:
            logger.exception("Background task failed")
            self.failed.emit(str(error) or type(error).__name__)
            return
        self.succeeded.emit(result)


class TaskTracker:
    """Keeps tasks alive until they finish, and lets the owner wait for them on close."""

    def __init__(self, parent: QObject) -> None:
        self.parent = parent
        self.tasks: set[BackgroundTask] = set()

    @property
    def isBusy(self) -> bool:
        return bool(self.tasks)

    def start(
        self,
        function: Callable[[], object],
        onSuccess: Callable[[object], None],
        onFailure: Callable[[str], None],
    ) -> BackgroundTask:
        task = BackgroundTask(function, self.parent)
        task.succeeded.connect(onSuccess)
        task.failed.connect(onFailure)
        task.finished.connect(lambda: self.forget(task))
        self.tasks.add(task)
        task.start()
        return task

    def forget(self, task: BackgroundTask) -> None:
        if task in self.tasks:
            self.tasks.discard(task)
            task.deleteLater()

    def waitForAll(self) -> None:
        for task in list(self.tasks):
            task.wait()
