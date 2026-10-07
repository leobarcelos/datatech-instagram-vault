from __future__ import annotations

from PySide6.QtCore import QObject, Signal, Slot

from dtiv.application.queue_service import QueueService


class QueueJobWorker(QObject):
    progress = Signal(int, str)
    finished = Signal(int, object)
    failed = Signal(int, str)
    cancelled = Signal(int)

    def __init__(self, service: QueueService, job_id: int):
        super().__init__()
        self.service = service
        self.job_id = job_id

    @Slot()
    def run(self):
        try:
            post = self.service.process_job(
                self.job_id,
                status_callback=lambda status: self.progress.emit(self.job_id, status),
            )
            if post is None:
                self.cancelled.emit(self.job_id)
            else:
                self.finished.emit(self.job_id, post)
        except Exception as exc:
            self.failed.emit(self.job_id, str(exc))
