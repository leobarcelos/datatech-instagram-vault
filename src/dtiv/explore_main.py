from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication, QMainWindow

from dtiv.application.archive_service import ArchiveService
from dtiv.application.download_destination import DownloadDestinationService
from dtiv.application.extractor_chain import ExtractorChain
from dtiv.application.queue_service import QueueService
from dtiv.application.saved_service import SavedService
from dtiv.connectors.gallery_dl import GalleryDlExtractor
from dtiv.connectors.session import BrowserSessionConfig
from dtiv.connectors.ytdlp import YtDlpExtractor
from dtiv.infrastructure.database import Database
from dtiv.infrastructure.paths import AppPaths
from dtiv.presentation.icons import camera_icon
from dtiv.presentation.pages.explore import ExplorePage
from dtiv.presentation.style import DTIV_STYLESHEET


def build_explore_services():
    paths = AppPaths.discover()
    paths.ensure()
    db = Database(paths.database / "dtiv.sqlite")
    db.create_schema_for_dev()
    session = BrowserSessionConfig.from_env()
    chain = ExtractorChain([GalleryDlExtractor(session), YtDlpExtractor(session)])
    archive = ArchiveService(db, paths, chain)
    saved = SavedService(db)
    destinations = DownloadDestinationService(paths)
    queue = QueueService(db, archive)
    return archive, saved, destinations, queue, paths


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("DTIV Explore")
    app.setWindowIcon(camera_icon(64))
    app.setStyleSheet(DTIV_STYLESHEET)

    archive, saved, destinations, queue, paths = build_explore_services()

    window = QMainWindow()
    window.setWindowTitle("DTIV Explore — 0.2.0-test.4")
    window.setWindowIcon(camera_icon(64))
    window.resize(1220, 820)
    page = ExplorePage(
        archive,
        saved,
        destinations,
        paths,
        lambda: None,
        lambda: None,
        queue.enqueue,
    )
    window.setCentralWidget(page)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
