from __future__ import annotations

from PySide6.QtCore import QObject, Signal, Slot

from dtiv.application.saved_service import SavedService
from dtiv.connectors.instagram_saved import InstagramSavedConnector


class SavedSyncWorker(QObject):
    progress = Signal(int, int)
    finished = Signal(object)
    failed = Signal(str)

    def __init__(
        self,
        connector: InstagramSavedConnector,
        service: SavedService,
        *,
        batch_size: int = 200,
        start_cursor: str | None = None,
    ):
        super().__init__()
        self.connector = connector
        self.service = service
        self.batch_size = batch_size
        self.start_cursor = start_cursor

    @Slot()
    def run(self):
        try:
            payload = self.connector.sync(
                max_posts=self.batch_size,
                start_cursor=self.start_cursor,
                progress=lambda count, pages: self.progress.emit(count, pages),
            )
            # Incremental batches are not authoritative full sweeps, even if a
            # final batch reaches the end of the remote feed. Therefore they
            # never mark older local rows as removed.
            result = self.service.apply_sync(
                payload,
                mark_missing=False,
                update_cursor=True,
            )
        except Exception as exc:
            self.failed.emit(str(exc))
            return
        self.finished.emit(result)
