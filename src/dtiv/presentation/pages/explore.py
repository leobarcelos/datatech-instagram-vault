from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QThread, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

try:
    from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineSettings
    from PySide6.QtWebEngineWidgets import QWebEngineView
    WEBENGINE_AVAILABLE = True
except ImportError:  # defensive fallback for incomplete PySide installations
    QWebEnginePage = None
    QWebEngineProfile = None
    QWebEngineSettings = None
    QWebEngineView = None
    WEBENGINE_AVAILABLE = False

from dtiv.application.archive_service import ArchiveService
from dtiv.application.download_destination import DownloadDestinationService
from dtiv.application.explore_url import canonical_instagram_post_url
from dtiv.application.saved_service import SavedService
from dtiv.infrastructure.paths import AppPaths
from dtiv.workers.download_worker import DownloadWorker, InspectWorker


class ExplorePage(QWidget):
    EXPLORE_URL = "https://www.instagram.com/explore/"

    def __init__(
        self,
        archive_service: ArchiveService,
        saved_service: SavedService,
        destination_service: DownloadDestinationService,
        paths: AppPaths,
        on_saved_changed,
        on_library_changed,
        on_enqueue,
    ):
        super().__init__()
        self.archive_service = archive_service
        self.saved_service = saved_service
        self.destination_service = destination_service
        self.paths = paths
        self.on_saved_changed = on_saved_changed
        self.on_library_changed = on_library_changed
        self.on_enqueue = on_enqueue
        self._inspect_thread = None
        self._inspect_worker = None
        self._download_thread = None
        self._download_worker = None
        self._pending_action: str | None = None
        self._pending_url: str | None = None

        layout = QVBoxLayout(self)
        title = QLabel("Explore")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        subtitle = QLabel(
            "Browse Instagram Explore in DTIV. Open a post or Reel, then save the reference locally or send it to the Queue."
        )
        subtitle.setObjectName("mutedText")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        toolbar = QHBoxLayout()
        self.back_button = QPushButton("←")
        self.forward_button = QPushButton("→")
        self.reload_button = QPushButton("Reload")
        self.home_button = QPushButton("Explore Home")
        self.address = QLineEdit()
        self.address.setReadOnly(True)
        self.address.setPlaceholderText("Instagram URL")
        toolbar.addWidget(self.back_button)
        toolbar.addWidget(self.forward_button)
        toolbar.addWidget(self.reload_button)
        toolbar.addWidget(self.home_button)
        toolbar.addWidget(self.address, 1)
        layout.addLayout(toolbar)

        actions = QHBoxLayout()
        self.save_button = QPushButton("Save to DTIV")
        self.save_button.setProperty("role", "primary")
        self.queue_button = QPushButton("Add to Queue")
        self.download_button = QPushButton("Download Now")
        self.download_button.setProperty("role", "accentOutline")
        self.open_external_button = QPushButton("Open Original")
        actions.addWidget(self.save_button)
        actions.addWidget(self.queue_button)
        actions.addWidget(self.download_button)
        actions.addStretch(1)
        actions.addWidget(self.open_external_button)
        layout.addLayout(actions)

        self.status = QLabel("Explore is ready")
        self.status.setObjectName("mutedText")
        layout.addWidget(self.status)

        if not WEBENGINE_AVAILABLE:
            fallback = QLabel(
                "Qt WebEngine is not available in this Python environment. Re-run setup_windows.ps1 or reinstall PySide6 to enable Explore."
            )
            fallback.setWordWrap(True)
            fallback.setObjectName("aboutCard")
            layout.addWidget(fallback, 1)
            self.web = None
            self._set_post_actions(False)
            return

        profile_root = paths.cache / "WebEngine" / "Explore"
        cache_root = profile_root / "Cache"
        profile_root.mkdir(parents=True, exist_ok=True)
        cache_root.mkdir(parents=True, exist_ok=True)

        self.profile = QWebEngineProfile("DTIVExplore", self)
        self.profile.setPersistentStoragePath(str(profile_root))
        self.profile.setCachePath(str(cache_root))
        self.profile.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies)

        self.web = QWebEngineView(self)
        page = QWebEnginePage(self.profile, self.web)
        self.web.setPage(page)
        settings = self.web.settings()
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalStorageEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.JavascriptEnabled, True)
        layout.addWidget(self.web, 1)

        self.back_button.clicked.connect(self.web.back)
        self.forward_button.clicked.connect(self.web.forward)
        self.reload_button.clicked.connect(self.web.reload)
        self.home_button.clicked.connect(lambda: self.web.setUrl(QUrl(self.EXPLORE_URL)))
        self.web.urlChanged.connect(self._url_changed)
        self.web.loadStarted.connect(lambda: self.status.setText("Loading Instagram…"))
        self.web.loadFinished.connect(self._load_finished)
        self.save_button.clicked.connect(lambda: self._inspect_then("save"))
        self.queue_button.clicked.connect(self._queue_current)
        self.download_button.clicked.connect(self._download_current)
        self.open_external_button.clicked.connect(self._open_external)

        self._set_post_actions(False)
        self.web.setUrl(QUrl(self.EXPLORE_URL))

    def refresh(self):
        if self.web is not None:
            self._url_changed(self.web.url())

    def _current_post_url(self) -> str | None:
        if self.web is None:
            return None
        return canonical_instagram_post_url(self.web.url().toString())

    def _url_changed(self, url: QUrl):
        raw = url.toString()
        self.address.setText(raw)
        post_url = canonical_instagram_post_url(raw)
        self._set_post_actions(post_url is not None)
        if post_url:
            self.status.setText("Post/Reel detected — ready for DTIV actions")
        elif "instagram.com" in raw:
            self.status.setText("Browse Explore and open a post or Reel to enable DTIV actions")

    def _load_finished(self, ok: bool):
        if not ok:
            self.status.setText("Instagram page failed to load. Check the connection or sign-in state.")
            return
        self._url_changed(self.web.url())

    def _set_post_actions(self, enabled: bool):
        self.save_button.setEnabled(enabled)
        self.queue_button.setEnabled(enabled)
        self.download_button.setEnabled(enabled)
        self.open_external_button.setEnabled(enabled)

    def _inspect_then(self, action: str):
        url = self._current_post_url()
        if not url:
            QMessageBox.information(self, "DTIV Explore", "Open a specific Instagram post or Reel first.")
            return
        self._pending_action = action
        self._pending_url = url
        self._set_post_actions(False)
        self.status.setText("Reading post metadata through the authenticated DTIV extractor…")
        self._inspect_thread = QThread(self)
        self._inspect_worker = InspectWorker(self.archive_service, url)
        self._inspect_worker.moveToThread(self._inspect_thread)
        self._inspect_thread.started.connect(self._inspect_worker.run)
        self._inspect_worker.finished.connect(self._inspect_finished)
        self._inspect_worker.failed.connect(self._inspect_failed)
        self._inspect_worker.finished.connect(self._inspect_thread.quit)
        self._inspect_worker.failed.connect(self._inspect_thread.quit)
        self._inspect_thread.finished.connect(self._inspect_thread.deleteLater)
        self._inspect_thread.start()

    def _inspect_finished(self, post):
        action = self._pending_action
        self._pending_action = None
        if action == "save":
            try:
                row = self.saved_service.save_reference(post)
            except Exception as exc:
                self._inspect_failed(str(exc))
                return
            self.status.setText(f"Saved to DTIV: @{row.username} / {row.shortcode} — original not downloaded")
            self.on_saved_changed()
        self._set_post_actions(self._current_post_url() is not None)

    def _inspect_failed(self, message: str):
        self._pending_action = None
        self.status.setText("Could not read post metadata")
        self._set_post_actions(self._current_post_url() is not None)
        QMessageBox.critical(self, "DTIV Explore", message)

    def _queue_current(self):
        url = self._current_post_url()
        if not url:
            return
        try:
            destination = self.destination_service.effective_root()
            job_id = self.on_enqueue(url, destination)
        except Exception as exc:
            QMessageBox.critical(self, "DTIV Queue", str(exc))
            return
        self.status.setText(f"Added to Queue as job #{job_id}")

    def _download_current(self):
        url = self._current_post_url()
        if not url:
            return
        destination = self.destination_service.effective_root()
        self._set_post_actions(False)
        self.status.setText(f"Downloading current post to {destination}…")
        self._download_thread = QThread(self)
        self._download_worker = DownloadWorker(self.archive_service, url, destination)
        self._download_worker.moveToThread(self._download_thread)
        self._download_thread.started.connect(self._download_worker.run)
        self._download_worker.finished.connect(self._download_finished)
        self._download_worker.failed.connect(self._download_failed)
        self._download_worker.finished.connect(self._download_thread.quit)
        self._download_worker.failed.connect(self._download_thread.quit)
        self._download_thread.finished.connect(self._download_thread.deleteLater)
        self._download_thread.start()

    def _download_finished(self, post):
        self.status.setText(f"Archived @{post.username} / {post.shortcode}")
        self._set_post_actions(self._current_post_url() is not None)
        self.on_library_changed()
        self.on_saved_changed()

    def _download_failed(self, message: str):
        self.status.setText("Explore download failed")
        self._set_post_actions(self._current_post_url() is not None)
        QMessageBox.critical(self, "DTIV Explore", message)

    def _open_external(self):
        url = self._current_post_url()
        if url:
            QDesktopServices.openUrl(QUrl(url))
