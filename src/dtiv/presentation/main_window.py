from __future__ import annotations

from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from dtiv.application.archive_service import ArchiveService
from dtiv.application.collection_service import CollectionService
from dtiv.application.download_destination import DownloadDestinationService
from dtiv.application.library_service import LibraryService
from dtiv.application.queue_controller import QueueController
from dtiv.application.queue_service import QueueService
from dtiv.application.saved_service import SavedService
from dtiv.application.thumbnail_service import ThumbnailService
from dtiv.connectors.instagram_saved import InstagramSavedConnector
from dtiv.infrastructure.ffmpeg import FFmpegInfo
from dtiv.infrastructure.paths import AppPaths
from dtiv.mobile.access import MobileAccessConfig
from dtiv.mobile.server import MobileAccessServer
from dtiv.presentation.pages.about import AboutPage
from dtiv.presentation.pages.collections import CollectionsPage
from dtiv.presentation.pages.downloader import DownloaderPage
from dtiv.presentation.pages.explore_launcher import ExploreLauncherPage
from dtiv.presentation.pages.dashboard import DashboardPage
from dtiv.presentation.pages.library import LibraryPage
from dtiv.presentation.pages.placeholder import PlaceholderPage
from dtiv.presentation.pages.queue import QueuePage
from dtiv.presentation.pages.saved import SavedPage
from dtiv.presentation.pages.settings import SettingsPage
from dtiv.presentation.icons import camera_icon


class MainWindow(QMainWindow):
    NAV = ["Dashboard", "Downloader", "Explore", "Saved", "Collections", "Library", "Queue", "History", "Settings", "About"]

    def __init__(
        self,
        archive_service: ArchiveService,
        library_service: LibraryService,
        queue_service: QueueService,
        collection_service: CollectionService,
        saved_service: SavedService,
        saved_connector: InstagramSavedConnector,
        destination_service: DownloadDestinationService,
        paths: AppPaths,
        ffmpeg_info: FFmpegInfo,
        mobile_config: MobileAccessConfig,
        mobile_server: MobileAccessServer,
    ):
        super().__init__()
        self.setWindowTitle("DataTech Instagram Vault — 0.2.0-test.4")
        self.setWindowIcon(camera_icon(64))
        self.resize(1280, 800)

        root = QWidget()
        self.setCentralWidget(root)
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(12, 14, 12, 12)
        side_layout.setSpacing(10)

        brand_panel = QWidget()
        brand_panel.setObjectName("brandPanel")
        brand_layout = QHBoxLayout(brand_panel)
        brand_layout.setContentsMargins(4, 4, 4, 10)
        brand_layout.setSpacing(10)

        brand_icon = QLabel()
        brand_icon.setObjectName("brandIcon")
        brand_icon.setPixmap(camera_icon(38).pixmap(38, 38))
        brand_layout.addWidget(brand_icon)

        brand_text = QWidget()
        brand_text.setObjectName("brandTextPanel")
        brand_text_layout = QVBoxLayout(brand_text)
        brand_text_layout.setContentsMargins(0, 0, 0, 0)
        brand_text_layout.setSpacing(0)
        brand_title = QLabel("DTIV")
        brand_title.setObjectName("brandTitle")
        brand_subtitle = QLabel("DataTech Instagram Vault")
        brand_subtitle.setObjectName("brandSubtitle")
        brand_text_layout.addWidget(brand_title)
        brand_text_layout.addWidget(brand_subtitle)
        brand_layout.addWidget(brand_text, 1)
        side_layout.addWidget(brand_panel)

        self.nav = QListWidget()
        self.nav.setObjectName("navList")
        for label in self.NAV:
            self.nav.addItem(QListWidgetItem(label))
        side_layout.addWidget(self.nav, 1)
        outer.addWidget(sidebar)

        self.stack = QStackedWidget()
        self.stack.setObjectName("contentStack")
        outer.addWidget(self.stack, 1)

        thumbnail_service = ThumbnailService(paths.thumbnails, ffmpeg_info=ffmpeg_info)
        self.library_page = LibraryPage(library_service, thumbnail_service)
        self.queue_controller = QueueController(queue_service, paths.root / "settings.json")
        self.collections_page = CollectionsPage(
            collection_service,
            destination_service,
            self.queue_controller.enqueue,
            thumbnail_service,
            paths.thumbnails,
        )
        self.saved_page = SavedPage(
            saved_service,
            saved_connector,
            collection_service,
            destination_service,
            self.queue_controller.enqueue,
            paths.thumbnails,
            on_collections_changed=self.collections_page.refresh,
        )
        self.queue_controller.library_changed.connect(self.library_page.refresh)
        self.queue_controller.library_changed.connect(self.collections_page.refresh)
        self.queue_controller.library_changed.connect(self.saved_page.refresh)
        self.queue_page = QueuePage(queue_service, self.queue_controller)

        def refresh_after_direct_download():
            self.library_page.refresh()
            self.collections_page.refresh()
            self.saved_page.refresh()

        self.downloader_page = DownloaderPage(
            archive_service,
            saved_service,
            destination_service,
            refresh_after_direct_download,
            self.saved_page.refresh,
            self.queue_controller.enqueue,
        )
        self.explore_page = ExploreLauncherPage(self)

        pages = [
            DashboardPage(),
            self.downloader_page,
            self.explore_page,
            self.saved_page,
            self.collections_page,
            self.library_page,
            self.queue_page,
            PlaceholderPage("History", "Histórico de downloads e erros classificados."),
            SettingsPage(paths, ffmpeg_info, destination_service, mobile_config, mobile_server),
            AboutPage(),
        ]
        for page in pages:
            self.stack.addWidget(page)

        self.nav.currentRowChanged.connect(self._navigate)
        self.nav.setCurrentRow(1)

    def _navigate(self, index: int):
        self.stack.setCurrentIndex(index)
        if self.NAV[index] == "Library":
            self.library_page.refresh()
        elif self.NAV[index] == "Queue":
            self.queue_page.refresh()
        elif self.NAV[index] == "Collections":
            self.collections_page.refresh()
        elif self.NAV[index] == "Saved":
            self.saved_page.refresh()
        elif self.NAV[index] == "Downloader":
            self.downloader_page.refresh_destination()
        elif self.NAV[index] == "Explore":
            self.explore_page.launch()
