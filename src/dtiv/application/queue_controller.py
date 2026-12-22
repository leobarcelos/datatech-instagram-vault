from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtCore import QObject, QThread, QTimer, Signal

from dtiv.application.queue_service import QueueService
from dtiv.workers.queue_worker import QueueJobWorker


class QueueController(QObject):
    changed = Signal()
    library_changed = Signal()

    def __init__(self, service: QueueService, settings_path: Path | None = None):
        super().__init__()
        self.service = service
        self.settings_path = Path(settings_path) if settings_path is not None else None
        self._thread: QThread | None = None
        self._worker: QueueJobWorker | None = None
        self._active_job_id: int | None = None
        self._paused = self._load_paused_state()
        self.service.recover_interrupted()
        QTimer.singleShot(0, self.kick)
        # Explore runs out-of-process in v0.2.0-dev.5 and can enqueue directly
        # into the shared SQLite queue. Poll lightly so the main controller
        # notices those externally-created jobs without coupling processes.
        self._external_queue_poll = QTimer(self)
        self._external_queue_poll.setInterval(1000)
        self._external_queue_poll.timeout.connect(self.kick)
        self._external_queue_poll.start()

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

    def retry_all_failed(self) -> int:
        changed = self.service.retry_all_failed()
        if changed:
            self.changed.emit()
            QTimer.singleShot(0, self.kick)
        return changed

    def cancel(self, job_id: int) -> bool:
        changed = self.service.cancel(job_id)
        if changed:
            self.changed.emit()
        return changed

    @property
    def paused(self) -> bool:
        return self._paused

    @property
    def active_job_id(self) -> int | None:
        return self._active_job_id

    def pause(self) -> None:
        if self._paused:
            return
        self._paused = True
        self._save_paused_state()
        self.changed.emit()

    def resume(self) -> None:
        if not self._paused:
            return
        self._paused = False
        self._save_paused_state()
        self.changed.emit()
        QTimer.singleShot(0, self.kick)


    def _load_paused_state(self) -> bool:
        if self.settings_path is None or not self.settings_path.exists():
            return False
        try:
            payload = json.loads(self.settings_path.read_text(encoding="utf-8"))
            return bool(payload.get("queue_paused", False)) if isinstance(payload, dict) else False
        except (OSError, json.JSONDecodeError):
            return False

    def _save_paused_state(self) -> None:
        if self.settings_path is None:
            return
        payload = {}
        if self.settings_path.exists():
            try:
                data = json.loads(self.settings_path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    payload = data
            except (OSError, json.JSONDecodeError):
                payload = {}
        payload["queue_paused"] = self._paused
        self.settings_path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.settings_path.with_suffix(".tmp")
        temp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        temp.replace(self.settings_path)

    def kick(self):
        if self._paused or self._thread is not None:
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
