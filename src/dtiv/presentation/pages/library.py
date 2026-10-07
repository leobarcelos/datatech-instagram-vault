from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QIcon, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from dtiv.application.library_service import LibraryRow, LibraryService
from dtiv.application.thumbnail_service import ThumbnailService


class LibraryPage(QWidget):
    def __init__(self, service: LibraryService, thumbnail_service: ThumbnailService):
        super().__init__()
        self.service = service
        self.thumbnail_service = thumbnail_service
        self.rows: list[LibraryRow] = []

        layout = QVBoxLayout(self)
        title = QLabel("Library")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        summary_row = QHBoxLayout()
        self.summary = QLabel("0 archived posts")
        self.summary.setObjectName("summaryText")
        summary_row.addWidget(self.summary, 1)
        self.refresh_button = QPushButton("Refresh / Clean Missing")
        self.refresh_button.setToolTip(
            "Refresh the Library and remove stale entries whose archived media was moved or deleted."
        )
        self.refresh_button.clicked.connect(self.refresh)
        summary_row.addWidget(self.refresh_button)
        layout.addLayout(summary_row)

        splitter = QSplitter(Qt.Horizontal)
        layout.addWidget(splitter, 1)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["Preview", "Account", "Type", "Files", "Archived", "Shortcode"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.setIconSize(QPixmap(72, 72).size())
        self.table.itemSelectionChanged.connect(self._selection_changed)
        self.table.itemDoubleClicked.connect(lambda *_: self._open_folder())
        splitter.addWidget(self.table)

        detail = QWidget()
        detail_layout = QVBoxLayout(detail)
        self.preview = QLabel("Select an archived item")
        self.preview.setObjectName("libraryPreview")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(300, 300)
        self.preview.setWordWrap(True)
        detail_layout.addWidget(self.preview)

        self.info = QLabel("")
        self.info.setWordWrap(True)
        self.info.setTextInteractionFlags(Qt.TextSelectableByMouse)
        detail_layout.addWidget(self.info)

        self.caption = QTextEdit()
        self.caption.setReadOnly(True)
        self.caption.setMaximumHeight(150)
        self.caption.setPlaceholderText("Caption")
        detail_layout.addWidget(self.caption)

        actions = QHBoxLayout()
        self.open_media_button = QPushButton("Open Media")
        self.open_media_button.setProperty("role", "primary")
        self.open_folder_button = QPushButton("Open Folder")
        self.open_original_button = QPushButton("Open Original")
        self.metadata_button = QPushButton("Show Metadata")
        actions.addWidget(self.open_media_button)
        actions.addWidget(self.open_folder_button)
        actions.addWidget(self.open_original_button)
        actions.addWidget(self.metadata_button)
        detail_layout.addLayout(actions)

        self.open_media_button.clicked.connect(self._open_media)
        self.open_folder_button.clicked.connect(self._open_folder)
        self.open_original_button.clicked.connect(self._open_original)
        self.metadata_button.clicked.connect(self._show_metadata)
        splitter.addWidget(detail)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)

        self._set_actions_enabled(False)
        self.refresh()

    def refresh(self):
        current_shortcode = self._selected_row().shortcode if self._selected_row() else None
        cleanup = self.service.cleanup_missing_items()
        self.rows = self.service.list_items()
        self.table.setRowCount(len(self.rows))
        summary = f"{len(self.rows)} archived post{'s' if len(self.rows) != 1 else ''}"
        if cleanup.removed_items:
            summary += (
                f" · {cleanup.removed_items} missing entr"
                f"{'ies' if cleanup.removed_items != 1 else 'y'} cleaned"
            )
        self.summary.setText(summary)

        selected_index = None
        for row_index, row in enumerate(self.rows):
            self.table.setRowHeight(row_index, 82)
            preview_item = QTableWidgetItem()
            thumb = self._thumbnail_for(row)
            if thumb is not None:
                preview_item.setIcon(QIcon(str(thumb)))
            else:
                preview_item.setText("VIDEO" if "video" in row.media_types else "MEDIA")
                preview_item.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row_index, 0, preview_item)

            values = [
                f"@{row.username}",
                row.media_summary,
                str(row.media_count),
                row.archived_at.replace("T", " "),
                row.shortcode,
            ]
            for column, value in enumerate(values, start=1):
                self.table.setItem(row_index, column, QTableWidgetItem(value))
            if current_shortcode == row.shortcode:
                selected_index = row_index

        self.table.resizeColumnToContents(0)
        self.table.resizeColumnToContents(1)
        self.table.resizeColumnToContents(2)
        self.table.resizeColumnToContents(3)
        self.table.resizeColumnToContents(4)

        if selected_index is not None:
            self.table.selectRow(selected_index)
        elif self.rows:
            self.table.selectRow(0)
        else:
            self._show_empty()

    def _thumbnail_for(self, row: LibraryRow) -> Path | None:
        if not row.preview_media_path:
            return None
        return self.thumbnail_service.get_or_create(row.preview_media_path, f"post_{row.post_id}")

    def _selected_row(self) -> LibraryRow | None:
        selected = self.table.selectionModel().selectedRows() if hasattr(self, "table") else []
        if not selected:
            return None
        index = selected[0].row()
        if 0 <= index < len(self.rows):
            return self.rows[index]
        return None

    def _selection_changed(self):
        row = self._selected_row()
        if row is None:
            self._show_empty()
            return

        self._set_actions_enabled(True)
        thumb = self._thumbnail_for(row)
        if thumb is not None:
            pixmap = QPixmap(str(thumb))
            self.preview.setPixmap(pixmap.scaled(360, 360, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            self.preview.setPixmap(QPixmap())
            self.preview.setText("Video preview unavailable\n\nFFmpeg could not generate a thumbnail for this video.")

        self.info.setText(
            f"<b>@{row.username}</b><br>"
            f"Shortcode: {row.shortcode}<br>"
            f"Media: {row.media_summary} · {row.media_count} file(s)<br>"
            f"Archived: {row.archived_at.replace('T', ' ')}<br>"
            f"Folder: {row.path}"
        )
        self.caption.setPlainText(row.caption or "(no caption available)")

    def _show_empty(self):
        self._set_actions_enabled(False)
        self.preview.setPixmap(QPixmap())
        self.preview.setText("No archived items yet")
        self.info.clear()
        self.caption.clear()

    def _set_actions_enabled(self, enabled: bool):
        self.open_media_button.setEnabled(enabled)
        self.open_folder_button.setEnabled(enabled)
        self.open_original_button.setEnabled(enabled)
        self.metadata_button.setEnabled(enabled)

    def _open_media(self):
        row = self._selected_row()
        if row is None or not row.first_media_path:
            return
        self._open_path(Path(row.first_media_path))

    def _open_folder(self):
        row = self._selected_row()
        if row is None:
            return
        self._open_path(Path(row.path))

    def _open_original(self):
        row = self._selected_row()
        if row is None or not row.permalink:
            return
        QDesktopServices.openUrl(QUrl(row.permalink))

    def _show_metadata(self):
        row = self._selected_row()
        if row is None:
            return
        path = Path(row.sidecar_path)
        if not path.exists():
            QMessageBox.warning(self, "DTIV", "metadata.json was not found for this item.")
            return
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            content = json.dumps(payload, ensure_ascii=False, indent=2)
        except (OSError, json.JSONDecodeError) as exc:
            QMessageBox.critical(self, "DTIV", f"Could not read metadata.json:\n{exc}")
            return

        dialog = QDialog(self)
        dialog.setWindowTitle(f"Metadata — @{row.username} / {row.shortcode}")
        dialog.resize(760, 560)
        layout = QVBoxLayout(dialog)
        text = QTextEdit()
        text.setReadOnly(True)
        text.setPlainText(content)
        layout.addWidget(text)
        close = QPushButton("Close")
        close.clicked.connect(dialog.accept)
        layout.addWidget(close)
        dialog.exec()

    @staticmethod
    def _open_path(path: Path):
        if not path.exists():
            return
        if sys.platform.startswith("win"):
            os.startfile(str(path))  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path)])
