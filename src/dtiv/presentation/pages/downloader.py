from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QThread
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from dtiv.application.archive_service import ArchiveService
from dtiv.application.download_destination import DownloadDestinationService
from dtiv.application.saved_service import SavedService
from dtiv.workers.download_worker import DownloadWorker, InspectWorker


class DownloaderPage(QWidget):
    def __init__(
        self,
        archive_service: ArchiveService,
        saved_service: SavedService,
        destination_service: DownloadDestinationService,
        on_library_changed,
        on_saved_changed,
        on_enqueue,
    ):
        super().__init__()
        self.archive_service = archive_service
        self.saved_service = saved_service
        self.destination_service = destination_service
        self.on_library_changed = on_library_changed
        self.on_saved_changed = on_saved_changed
        self.on_enqueue = on_enqueue
        self._thread = None
        self._worker = None
        self._inspect_thread = None
        self._inspect_worker = None
        self._last_analyzed_url: str | None = None
        self._last_analyzed_post = None
        self._destination_override: Path | None = None

        layout = QVBoxLayout(self)
        title = QLabel("Downloader")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        row = QHBoxLayout()
        self.url = QLineEdit()
        self.url.setPlaceholderText("Cole uma URL de post/reel do Instagram…")
        row.addWidget(self.url, 1)
        self.analyze_button = QPushButton("Analyze")
        self.analyze_button.setProperty("role", "accentOutline")
        self.save_button = QPushButton("Save Reference")
        self.save_button.setProperty("role", "accentOutline")
        self.queue_button = QPushButton("Add to Queue")
        self.download_button = QPushButton("Download Now")
        self.download_button.setProperty("role", "primary")
        self.save_button.setEnabled(False)
        self.queue_button.setEnabled(False)
        self.download_button.setEnabled(False)
        row.addWidget(self.analyze_button)
        row.addWidget(self.save_button)
        row.addWidget(self.queue_button)
        row.addWidget(self.download_button)
        layout.addLayout(row)

        destination_row = QHBoxLayout()
        destination_row.addWidget(QLabel("Destination:"))
        self.destination_label = QLabel("")
        self.destination_label.setWordWrap(True)
        self.destination_label.setObjectName("mutedText")
        destination_row.addWidget(self.destination_label, 1)
        self.choose_destination_button = QPushButton("Choose Folder…")
        self.use_default_button = QPushButton("Use Default")
        destination_row.addWidget(self.choose_destination_button)
        destination_row.addWidget(self.use_default_button)
        layout.addLayout(destination_row)
        self._refresh_destination_label()

        self.details = QTextEdit()
        self.details.setReadOnly(True)
        self.details.setPlaceholderText("Os metadados analisados aparecerão aqui.")
        layout.addWidget(self.details, 1)

        self.status = QLabel("Ready")
        layout.addWidget(self.status)

        self.url.textChanged.connect(self._url_changed)
        self.analyze_button.clicked.connect(self._analyze)
        self.save_button.clicked.connect(self._save_reference)
        self.queue_button.clicked.connect(self._enqueue)
        self.download_button.clicked.connect(self._download)
        self.choose_destination_button.clicked.connect(self._choose_destination)
        self.use_default_button.clicked.connect(self._use_default_destination)

    def refresh_destination(self):
        self._refresh_destination_label()

    def _effective_destination(self) -> Path:
        return self._destination_override or self.destination_service.effective_root()

    def _refresh_destination_label(self):
        if self._destination_override is not None:
            self.destination_label.setText(f"This download: {self._destination_override}")
        else:
            config = self.destination_service.get()
            suffix = "DTIV Library" if config.using_builtin_library else "configured default"
            self.destination_label.setText(f"{config.default_root} ({suffix})")

    def _choose_destination(self):
        selected = QFileDialog.getExistingDirectory(
            self,
            "Choose download destination",
            str(self._effective_destination()),
        )
        if selected:
            self._destination_override = Path(selected).resolve()
            self._refresh_destination_label()

    def _use_default_destination(self):
        self._destination_override = None
        self._refresh_destination_label()

    def _url_changed(self):
        if self.url.text().strip() != (self._last_analyzed_url or ""):
            self._last_analyzed_post = None
            self.save_button.setEnabled(False)
            self.queue_button.setEnabled(False)
            self.download_button.setEnabled(False)
            self.status.setText("Analyze the URL before downloading or saving a reference")

    def _analyze(self):
        url = self.url.text().strip()
        if not url:
            return
        self.status.setText("Analyzing…")
        self.analyze_button.setEnabled(False)
        self.save_button.setEnabled(False)
        self.queue_button.setEnabled(False)
        self.download_button.setEnabled(False)

        self._inspect_thread = QThread(self)
        self._inspect_worker = InspectWorker(self.archive_service, url)
        self._inspect_worker.moveToThread(self._inspect_thread)
        self._inspect_thread.started.connect(self._inspect_worker.run)
        self._inspect_worker.finished.connect(self._analysis_finished)
        self._inspect_worker.failed.connect(self._analysis_failed)
        self._inspect_worker.finished.connect(self._inspect_thread.quit)
        self._inspect_worker.failed.connect(self._inspect_thread.quit)
        self._inspect_thread.finished.connect(self._inspect_thread.deleteLater)
        self._inspect_thread.start()

    def _analysis_finished(self, post):
        if not post.has_valid_identity:
            self._analysis_failed("A análise terminou sem username válido; as ações foram bloqueadas.")
            return
        self._last_analyzed_url = self.url.text().strip()
        self._last_analyzed_post = post
        caption = post.caption if post.caption else "(sem legenda ou não fornecida pelo Instagram)"
        preview = post.preview_url or "(not available)"
        self.details.setPlainText(
            f"Username: @{post.username}\n"
            f"Shortcode: {post.shortcode}\n"
            f"Type: {post.media_type} · {post.media_count} media item(s)\n"
            f"Extractor: {post.extractor}\n"
            f"Session: {post.auth_source or 'unknown'}\n"
            f"Preview: {preview}\n\n"
            f"Caption:\n{caption}"
        )
        self.status.setText("Ready to save reference, queue or download")
        self.analyze_button.setEnabled(True)
        self.save_button.setEnabled(True)
        self.queue_button.setEnabled(True)
        self.download_button.setEnabled(True)

    def _analysis_failed(self, message: str):
        self._last_analyzed_url = None
        self._last_analyzed_post = None
        self.status.setText("Analysis failed")
        self.analyze_button.setEnabled(True)
        self.save_button.setEnabled(False)
        self.queue_button.setEnabled(False)
        self.download_button.setEnabled(False)
        QMessageBox.critical(self, "DTIV", message)

    def _save_reference(self):
        url = self.url.text().strip()
        post = self._last_analyzed_post
        if not url or url != self._last_analyzed_url or post is None:
            QMessageBox.warning(self, "DTIV", "Analise esta URL com sucesso antes de salvar a referência.")
            return
        try:
            row = self.saved_service.save_reference(post)
        except Exception as exc:
            QMessageBox.critical(self, "DTIV Saved", str(exc))
            return
        self.status.setText(f"Saved reference @{row.username} / {row.shortcode} — original not downloaded")
        self.on_saved_changed()

    def _enqueue(self):
        url = self.url.text().strip()
        if not url or url != self._last_analyzed_url:
            QMessageBox.warning(self, "DTIV", "Analise esta URL com sucesso antes de adicioná-la à fila.")
            return
        try:
            destination = self._effective_destination()
            job_id = self.on_enqueue(url, destination)
        except Exception as exc:
            QMessageBox.critical(self, "DTIV Queue", str(exc))
            return
        self.status.setText(f"Queued as job #{job_id} → {destination}")

    def _download(self):
        url = self.url.text().strip()
        if not url or url != self._last_analyzed_url:
            QMessageBox.warning(self, "DTIV", "Analise esta URL com sucesso antes de fazer o download.")
            return
        self.download_button.setEnabled(False)
        self.save_button.setEnabled(False)
        self.queue_button.setEnabled(False)
        self.analyze_button.setEnabled(False)
        destination = self._effective_destination()
        self.status.setText(f"Downloading to {destination}…")

        self._thread = QThread(self)
        self._worker = DownloadWorker(self.archive_service, url, destination)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.finished.connect(self._download_finished)
        self._worker.failed.connect(self._download_failed)
        self._worker.finished.connect(self._thread.quit)
        self._worker.failed.connect(self._thread.quit)
        self._thread.finished.connect(self._thread.deleteLater)
        self._thread.start()

    def _download_finished(self, post):
        self.status.setText(f"Archived @{post.username} / {post.shortcode} → {self._effective_destination()}")
        self.download_button.setEnabled(True)
        self.save_button.setEnabled(True)
        self.queue_button.setEnabled(True)
        self.analyze_button.setEnabled(True)
        self.on_library_changed()
        self.on_saved_changed()

    def _download_failed(self, message: str):
        self.status.setText("Download failed")
        self.download_button.setEnabled(True)
        self.save_button.setEnabled(True)
        self.queue_button.setEnabled(True)
        self.analyze_button.setEnabled(True)
        QMessageBox.critical(self, "DTIV download failed", message)
