from __future__ import annotations

from PySide6.QtCore import QObject, Signal, Slot

from dtiv.application.archive_service import ArchiveService


class InspectWorker(QObject):
    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, service: ArchiveService, url: str, destination_root=None):
        super().__init__()
        self.service = service
        self.url = url
        self.destination_root = destination_root

    @Slot()
    def run(self):
        try:
            self.finished.emit(self.service.inspect(self.url))
        except Exception as exc:
            self.failed.emit(str(exc))


class DownloadWorker(QObject):
    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, service: ArchiveService, url: str, destination_root=None):
        super().__init__()
        self.service = service
        self.url = url
        self.destination_root = destination_root

    @Slot()
    def run(self):
        try:
            post = self.service.archive_url(self.url, destination_root=self.destination_root)
            self.finished.emit(post)
        except Exception as exc:
            self.failed.emit(str(exc))
