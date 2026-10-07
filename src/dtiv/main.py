from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from dtiv.application.archive_service import ArchiveService
from dtiv.application.collection_service import CollectionService
from dtiv.application.download_destination import DownloadDestinationService
from dtiv.application.extractor_chain import ExtractorChain
from dtiv.application.library_service import LibraryService
from dtiv.application.queue_service import QueueService
from dtiv.application.saved_service import SavedService
from dtiv.connectors.gallery_dl import GalleryDlExtractor
from dtiv.connectors.instagram_saved import InstagramSavedConnector
from dtiv.connectors.session import BrowserSessionConfig
from dtiv.connectors.ytdlp import YtDlpExtractor
from dtiv.infrastructure.database import Database
from dtiv.infrastructure.ffmpeg import FFmpegLocator
from dtiv.infrastructure.paths import AppPaths
from dtiv.presentation.main_window import MainWindow
from dtiv.presentation.icons import camera_icon
from dtiv.presentation.style import DTIV_STYLESHEET


def build_services():
    paths = AppPaths.discover()
    paths.ensure()
    db = Database(paths.database / "dtiv.sqlite")
    db.create_schema_for_dev()
    session = BrowserSessionConfig.from_env()
    chain = ExtractorChain([GalleryDlExtractor(session), YtDlpExtractor(session)])
    archive = ArchiveService(db, paths, chain)
    library = LibraryService(db)
    queue = QueueService(db, archive)
    collections = CollectionService(db)
    saved = SavedService(db)
    saved_connector = InstagramSavedConnector(session)
    destinations = DownloadDestinationService(paths)
    ffmpeg = FFmpegLocator.discover()
    return archive, library, queue, collections, saved, saved_connector, destinations, paths, ffmpeg


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("DataTech Instagram Vault")
    app.setWindowIcon(camera_icon(64))
    app.setStyleSheet(DTIV_STYLESHEET)
    archive, library, queue, collections, saved, saved_connector, destinations, paths, ffmpeg = build_services()
    window = MainWindow(archive, library, queue, collections, saved, saved_connector, destinations, paths, ffmpeg)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
