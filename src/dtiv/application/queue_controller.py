from __future__ import annotations

from PySide6.QtCore import QObject, QThread, QTimer, Signal

from dtiv.application.queue_service import QueueService
from dtiv.workers.queue_worker import QueueJobWorker


class QueueController(QObject):
    changed = Signal()
    library_changed = Signal()

    def __init__(self, service: QueueService):
        super().__init__()
        self.service = service
        self._thread: QThread | None = None
        self._worker: QueueJobWorker | None = None
        self._active_job_id: int | None = None
        self.service.recover_interrupted()
        QTimer.singleShot(0, self.kick)

    def enqueue(self, url: str, destination_root=None) -> int:
        job_id = self.service.enqueue(url, destination_root=destination_root)
        self.changed.emit()
        QTimer.singleShot(0, self.kick)
        return job_id

    def retry(self, job_id: int) -> bool:
        changed = self.service.retry(job_id)
        if changed:
            self.changed.emit()
            QTimer.singleShot(0, self.kick)
        return changed

    def cancel(self, job_id: int) -> bool:
        changed = self.service.cancel(job_id)
        if changed:
            self.changed.emit()
        return changed

    def kick(self):
        if self._thread is not None:
            return
        job_id = self.service.next_queued_job_id()
        if job_id is None:
            return

        self._active_job_id = job_id
        self._thread = QThread(self)
        self._worker = QueueJobWorker(self.service, job_id)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.progress.connect(self._on_progress)
        self._worker.finished.connect(self._on_finished)
        self._worker.failed.connect(self._on_failed)
        self._worker.cancelled.connect(self._on_cancelled)
        self._worker.finished.connect(self._thread.quit)
        self._worker.failed.connect(self._thread.quit)
        self._worker.cancelled.connect(self._thread.quit)
        self._thread.finished.connect(self._thread_finished)
        self._thread.start()
        self.changed.emit()

    def _on_progress(self, _job_id: int, _status: str):
        self.changed.emit()

    def _on_finished(self, _job_id: int, _post):
        self.changed.emit()
        self.library_changed.emit()

    def _on_failed(self, _job_id: int, _message: str):
        self.changed.emit()

    def _on_cancelled(self, _job_id: int):
        self.changed.emit()

    def _thread_finished(self):
        if self._worker is not None:
            self._worker.deleteLater()
        if self._thread is not None:
            self._thread.deleteLater()
        self._worker = None
        self._thread = None
        self._active_job_id = None
        self.changed.emit()
        QTimer.singleShot(50, self.kick)
