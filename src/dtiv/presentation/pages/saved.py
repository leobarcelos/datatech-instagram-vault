from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QByteArray, QSize, Qt, QThread, QUrl
from PySide6.QtGui import QBrush, QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QStyledItemDelegate,
    QVBoxLayout,
    QWidget,
)

from dtiv.application.collection_service import CollectionError, CollectionService
from dtiv.application.download_destination import DownloadDestinationService
from dtiv.application.saved_service import SavedCollectionRow, SavedRow, SavedService
from dtiv.connectors.instagram_saved import InstagramSavedConnector
from dtiv.workers.saved_worker import SavedSyncWorker
from dtiv.presentation.saved_preview import SavedPreviewDialog


class _CheckedCardDelegate(QStyledItemDelegate):
    """Paint an explicit DTIV neon border around checked Saved cards.

    Checkbox state is the source of truth for batch selection; QListWidget's
    native selection model is intentionally disabled so checking a new card
    never clears cards that were checked previously.
    """

    def paint(self, painter, option, index):
        super().paint(painter, option, index)
        if index.data(Qt.CheckStateRole) == Qt.Checked:
            painter.save()
            painter.setRenderHint(QPainter.Antialiasing, True)
            painter.setBrush(Qt.NoBrush)
            painter.setPen(QPen(QColor("#FF1744"), 3))
            painter.drawRoundedRect(option.rect.adjusted(2, 2, -2, -2), 10, 10)
            painter.restore()


class SavedPage(QWidget):
    ROLE_POST_ID = Qt.UserRole
    ROLE_PERMALINK = Qt.UserRole + 1
    ROLE_PREVIEW = Qt.UserRole + 2
    ROLE_SHORTCODE = Qt.UserRole + 3
    ROLE_ARCHIVED = Qt.UserRole + 4
    ROLE_IN_DTIV_COLLECTION = Qt.UserRole + 5

    BATCH_SIZE = 50
    PAGE_SIZE = 50

    def __init__(
        self,
        service: SavedService,
        connector: InstagramSavedConnector,
        collection_service: CollectionService,
        destination_service: DownloadDestinationService,
        on_enqueue,
        thumbnail_root: Path,
        on_collections_changed=None,
    ):
        super().__init__()
        self.service = service
        self.connector = connector
        self.collection_service = collection_service
        self.destination_service = destination_service
        self.on_enqueue = on_enqueue
        self.on_collections_changed = on_collections_changed or (lambda: None)
        self.thumbnail_root = thumbnail_root / "saved"
        self.thumbnail_root.mkdir(parents=True, exist_ok=True)
        self.rows: list[SavedRow] = []
        self.visible_rows: list[SavedRow] = []
        self.collections: list[SavedCollectionRow] = []
        self._page_index = 0
        self._page_count = 1
        self._thread: QThread | None = None
        self._worker: SavedSyncWorker | None = None
        self._sync_is_continuation = False
        self._network = QNetworkAccessManager(self)
        self._network.finished.connect(self._thumbnail_finished)
        self._pending_replies: dict[QNetworkReply, QListWidgetItem] = {}
        self._rendering_items = False

        outer = QVBoxLayout(self)
        title = QLabel("Saved")
        title.setObjectName("pageTitle")
        outer.addWidget(title)

        note = QLabel(
            "Instagram Saved and references saved directly in DTIV live here without requiring an original download. "
            "Instagram indexing uses 50-post checkpoints. The local Saved gallery is paginated in pages of 50."
        )
        note.setObjectName("mutedText")
        note.setWordWrap(True)
        outer.addWidget(note)

        sync_row = QHBoxLayout()
        self.sync_button = QPushButton("Sync First 50")
        self.sync_button.setProperty("role", "accentOutline")
        self.sync_next_button = QPushButton("Sync Next 50")
        self.refresh_button = QPushButton("Refresh View")
        self.sync_status = QLabel("Not synced yet")
        self.sync_status.setObjectName("mutedText")
        sync_row.addWidget(self.sync_button)
        sync_row.addWidget(self.sync_next_button)
        sync_row.addWidget(self.refresh_button)
        sync_row.addWidget(self.sync_status, 1)
        outer.addLayout(sync_row)

        filter_row = QHBoxLayout()
        filter_row.addWidget(QLabel("Instagram Collection:"))
        self.collection_filter = QComboBox()
        self.collection_filter.setMinimumWidth(240)
        filter_row.addWidget(self.collection_filter)
        filter_row.addWidget(QLabel("DTIV Collection:"))
        self.dtiv_collection_filter = QComboBox()
        self.dtiv_collection_filter.setMinimumWidth(200)
        filter_row.addWidget(self.dtiv_collection_filter)
        filter_row.addWidget(QLabel("Status:"))
        self.archive_filter = QComboBox()
        self.archive_filter.addItem("All", "all")
        self.archive_filter.addItem("Not downloaded", "pending")
        self.archive_filter.addItem("Archived", "archived")
        filter_row.addWidget(self.archive_filter)
        filter_row.addWidget(QLabel("Type:"))
        self.media_filter = QComboBox()
        self.media_filter.addItem("All media", "all")
        self.media_filter.addItem("Images", "image")
        self.media_filter.addItem("Videos", "video")
        self.media_filter.addItem("Carousels", "carousel")
        filter_row.addWidget(self.media_filter)
        filter_row.addWidget(QLabel("Sort:"))
        self.sort_filter = QComboBox()
        self.sort_filter.addItem("Newest indexed", "newest")
        self.sort_filter.addItem("Oldest indexed", "oldest")
        self.sort_filter.addItem("Username A–Z", "username")
        filter_row.addWidget(self.sort_filter)
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search username or shortcode…")
        self.search_box.setClearButtonEnabled(True)
        self.search_box.setMinimumWidth(220)
        filter_row.addWidget(self.search_box)
        filter_row.addStretch(1)
        self.summary = QLabel("0 saved")
        self.summary.setObjectName("summaryText")
        filter_row.addWidget(self.summary)
        outer.addLayout(filter_row)

        self.grid = QListWidget()
        self.grid.setObjectName("savedGrid")
        self.grid.setViewMode(QListWidget.IconMode)
        self.grid.setResizeMode(QListWidget.Adjust)
        self.grid.setMovement(QListWidget.Static)
        self.grid.setSelectionMode(QAbstractItemView.NoSelection)
        self.grid.setItemDelegate(_CheckedCardDelegate(self.grid))
        self.grid.setIconSize(QSize(176, 176))
        self.grid.setGridSize(QSize(220, 260))
        self.grid.setWordWrap(True)
        self.grid.setSpacing(8)
        outer.addWidget(self.grid, 1)

        actions = QHBoxLayout()
        self.select_all_button = QPushButton("Select All Visible")
        self.invert_button = QPushButton("Invert Selection")
        self.clear_button = QPushButton("Clear Selection")
        self.selection_summary = QLabel("0 selected")
        self.selection_summary.setObjectName("summaryText")
        self.previous_page_button = QPushButton("Previous")
        self.page_label = QLabel("Page 1 of 1")
        self.page_label.setObjectName("mutedText")
        self.page_jump = QSpinBox()
        self.page_jump.setMinimum(1)
        self.page_jump.setMaximum(1)
        self.page_jump.setPrefix("Page ")
        self.page_jump.setMaximumWidth(110)
        self.next_page_button = QPushButton("Next")
        self.add_collection_button = QPushButton("Add to Collection…")
        self.add_collection_button.setProperty("role", "accentOutline")
        self.download_to_button = QPushButton("Download To…")
        self.download_button = QPushButton("Download Selected")
        self.download_button.setProperty("role", "primary")
        actions.addWidget(self.select_all_button)
        actions.addWidget(self.invert_button)
        actions.addWidget(self.clear_button)
        actions.addWidget(self.selection_summary)
        actions.addWidget(self.previous_page_button)
        actions.addWidget(self.page_label)
        actions.addWidget(self.page_jump)
        actions.addWidget(self.next_page_button)
        actions.addStretch(1)
        actions.addWidget(self.add_collection_button)
        actions.addWidget(self.download_to_button)
        actions.addWidget(self.download_button)
        outer.addLayout(actions)

        self.sync_button.clicked.connect(self._sync_first_batch)
        self.sync_next_button.clicked.connect(self._sync_next_batch)
        self.refresh_button.clicked.connect(self.refresh)
        self.collection_filter.currentIndexChanged.connect(self._filters_changed)
        self.dtiv_collection_filter.currentIndexChanged.connect(self._filters_changed)
        self.archive_filter.currentIndexChanged.connect(self._filters_changed)
        self.media_filter.currentIndexChanged.connect(self._filters_changed)
        self.sort_filter.currentIndexChanged.connect(self._filters_changed)
        self.search_box.textChanged.connect(self._filters_changed)
        self.select_all_button.clicked.connect(self._select_all_visible)
        self.invert_button.clicked.connect(self._invert_selection)
        self.clear_button.clicked.connect(self._clear_selection)
        self.grid.itemChanged.connect(self._check_state_changed)
        self.previous_page_button.clicked.connect(self._previous_page)
        self.next_page_button.clicked.connect(self._next_page)
        self.page_jump.valueChanged.connect(self._jump_to_page)
        self.add_collection_button.clicked.connect(self._add_selected_to_collection)
        self.download_to_button.clicked.connect(self._download_selected_to)
        self.download_button.clicked.connect(self._download_selected)
        self.grid.itemDoubleClicked.connect(self._open_preview)

        self.refresh()

    def refresh(self, *, preserve_page: bool = True):
        current_collection = self.collection_filter.currentData() if self.collection_filter.count() else None
        self.collections = self.service.list_collections()
        self.collection_filter.blockSignals(True)
        self.collection_filter.clear()
        self.collection_filter.addItem("All Saved", None)
        selected_index = 0
        for index, collection in enumerate(self.collections, start=1):
            self.collection_filter.addItem(f"{collection.name} ({collection.post_count})", collection.id)
            if collection.id == current_collection:
                selected_index = index
        self.collection_filter.setCurrentIndex(selected_index)
        self.collection_filter.blockSignals(False)

        current_dtiv = self.dtiv_collection_filter.currentData() if self.dtiv_collection_filter.count() else None
        dtiv_collections = self.collection_service.list_collections()
        self.dtiv_collection_filter.blockSignals(True)
        self.dtiv_collection_filter.clear()
        self.dtiv_collection_filter.addItem("All DTIV Collections", None)
        dtiv_selected_index = 0
        for index, collection in enumerate(dtiv_collections, start=1):
            self.dtiv_collection_filter.addItem(f"{collection.name} ({collection.post_count})", collection.id)
            if collection.id == current_dtiv:
                dtiv_selected_index = index
        self.dtiv_collection_filter.setCurrentIndex(dtiv_selected_index)
        self.dtiv_collection_filter.blockSignals(False)
        if not preserve_page:
            self._page_index = 0
        self._render()
        self._update_sync_controls()

    def _filters_changed(self):
        self._page_index = 0
        self._render()

    def _previous_page(self):
        if self._page_index > 0:
            self._page_index -= 1
            self._render()

    def _next_page(self):
        if self._page_index + 1 < self._page_count:
            self._page_index += 1
            self._render()

    def _jump_to_page(self, page_number: int):
        target = max(0, int(page_number) - 1)
        if target != self._page_index:
            self._page_index = target
            self._render()

    def _render(self):
        collection_id = self.collection_filter.currentData()
        dtiv_collection_id = self.dtiv_collection_filter.currentData()
        archive_filter = self.archive_filter.currentData() or "all"
        search_text = self.search_box.text()
        media_type = self.media_filter.currentData() or "all"
        sort_by = self.sort_filter.currentData() or "newest"
        total = self.service.count_saved(collection_id=collection_id, dtiv_collection_id=dtiv_collection_id, archive_filter=archive_filter, search_text=search_text, media_type=media_type)
        self._page_count = max(1, (total + self.PAGE_SIZE - 1) // self.PAGE_SIZE)
        self._page_index = min(self._page_index, self._page_count - 1)
        start = self._page_index * self.PAGE_SIZE
        self.visible_rows = self.service.list_saved_page(
            offset=start,
            limit=self.PAGE_SIZE,
            collection_id=collection_id,
            dtiv_collection_id=dtiv_collection_id,
            archive_filter=archive_filter,
            search_text=search_text,
            media_type=media_type,
            sort_by=sort_by,
        )
        self.rows = self.visible_rows
        end = start + len(self.visible_rows)

        for reply in list(self._pending_replies):
            reply.abort()
        self._pending_replies.clear()
        self._rendering_items = True
        self.grid.clear()
        for row in self.visible_rows:
            state = "ARCHIVED" if row.archived else "SAVED"
            kind = "Carousel" if row.media_type == "carousel" else row.media_type.title()
            text = f"@{row.username}\n{kind} · {row.media_count}\n[{state} · {row.source_label}]"
            item = QListWidgetItem(text)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Unchecked)
            item.setTextAlignment(Qt.AlignHCenter | Qt.AlignTop)
            item.setData(self.ROLE_POST_ID, row.post_id)
            item.setData(self.ROLE_PERMALINK, row.permalink)
            item.setData(self.ROLE_PREVIEW, row.preview_url or "")
            item.setData(self.ROLE_SHORTCODE, row.shortcode)
            item.setData(self.ROLE_ARCHIVED, row.archived)
            item.setData(self.ROLE_IN_DTIV_COLLECTION, row.in_dtiv_collection)
            if row.in_dtiv_collection:
                item.setForeground(QBrush(QColor("#8A8A8A")))
                item.setToolTip("Already organized in a DTIV Collection.")
            self.grid.addItem(item)
            self._load_thumbnail(item, row)
        self._rendering_items = False

        archived_total = self.service.count_saved(collection_id=collection_id, dtiv_collection_id=dtiv_collection_id, archive_filter="archived", search_text=search_text, media_type=media_type)
        if total:
            shown_range = f"{start + 1}-{end}"
        else:
            shown_range = "0"
        self.summary.setText(
            f"{shown_range} of {total} matched · {archived_total} archived"
        )
        self.page_label.setText(f"Page {self._page_index + 1} of {self._page_count}")
        self.page_jump.blockSignals(True)
        self.page_jump.setMaximum(self._page_count)
        self.page_jump.setValue(self._page_index + 1)
        self.page_jump.blockSignals(False)
        self.previous_page_button.setEnabled(self._page_index > 0)
        self.next_page_button.setEnabled(self._page_index + 1 < self._page_count)
        enabled = bool(self.visible_rows)
        self.select_all_button.setEnabled(enabled)
        self.invert_button.setEnabled(enabled)
        self.clear_button.setEnabled(enabled)
        self._update_selection_state()

    def _placeholder_icon(self, media_type: str) -> QIcon:
        pixmap = QPixmap(176, 176)
        pixmap.fill(Qt.transparent)
        return QIcon(pixmap)

    def _load_thumbnail(self, item: QListWidgetItem, row: SavedRow):
        cache = self.thumbnail_root / f"{row.shortcode}.jpg"
        if cache.exists():
            pixmap = QPixmap(str(cache))
            if not pixmap.isNull():
                self._set_thumbnail_icon(item, pixmap)
                return
        if not row.preview_url:
            item.setIcon(self._placeholder_icon(row.media_type))
            return
        request = QNetworkRequest(QUrl(row.preview_url))
        request.setRawHeader(b"User-Agent", b"Mozilla/5.0")
        reply = self._network.get(request)
        reply.setProperty("dtiv_shortcode", row.shortcode)
        self._pending_replies[reply] = item

    def _thumbnail_finished(self, reply: QNetworkReply):
        item = self._pending_replies.pop(reply, None)
        if item is None:
            reply.deleteLater()
            return
        if reply.error() == QNetworkReply.NoError:
            data: QByteArray = reply.readAll()
            pixmap = QPixmap()
            if pixmap.loadFromData(data):
                shortcode = str(reply.property("dtiv_shortcode") or "thumb")
                cache = self.thumbnail_root / f"{shortcode}.jpg"
                pixmap.save(str(cache), "JPG", 86)
                try:
                    self._set_thumbnail_icon(item, pixmap)
                except RuntimeError:
                    pass
        reply.deleteLater()


    def _set_thumbnail_icon(self, item: QListWidgetItem, pixmap: QPixmap):
        if bool(item.data(self.ROLE_IN_DTIV_COLLECTION)):
            pixmap = self._faded_pixmap(pixmap)
        item.setIcon(QIcon(pixmap))

    @staticmethod
    def _faded_pixmap(pixmap: QPixmap) -> QPixmap:
        faded = QPixmap(pixmap.size())
        faded.fill(Qt.transparent)
        painter = QPainter(faded)
        painter.setOpacity(0.42)
        painter.drawPixmap(0, 0, pixmap)
        painter.end()
        return faded

    def _sync_first_batch(self):
        self.service.reset_sync_state()
        self._page_index = 0
        self._start_sync(start_cursor=None, continuation=False)

    def _sync_next_batch(self):
        state = self.service.sync_state()
        if state.reached_end:
            QMessageBox.information(self, "DTIV Saved", "The indexed Instagram Saved feed has already reached its end.")
            return
        if not state.next_cursor:
            QMessageBox.information(self, "DTIV Saved", "Sync the first 50 posts before loading the next checkpoint.")
            return
        self._start_sync(start_cursor=state.next_cursor, continuation=True)

    def _start_sync(self, *, start_cursor: str | None, continuation: bool):
        if self._thread is not None:
            return
        self._sync_is_continuation = continuation
        self.sync_button.setEnabled(False)
        self.sync_next_button.setEnabled(False)
        self.sync_status.setText("Syncing next 50…" if continuation else "Syncing first 50…")

        self._thread = QThread(self)
        self._worker = SavedSyncWorker(
            self.connector,
            self.service,
            batch_size=self.BATCH_SIZE,
            start_cursor=start_cursor,
        )
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.progress.connect(self._sync_progress)
        self._worker.finished.connect(self._sync_finished)
        self._worker.failed.connect(self._sync_failed)
        self._worker.finished.connect(self._thread.quit)
        self._worker.failed.connect(self._thread.quit)
        self._thread.finished.connect(self._sync_thread_finished)
        self._thread.start()

    def _sync_progress(self, count: int, pages: int):
        self.sync_status.setText(f"Indexing batch… {count}/{self.BATCH_SIZE} posts · {pages} page(s)")

    def _sync_finished(self, result):
        message = (
            f"Batch indexed: {result.posts_seen} posts · {result.collections_seen} collections · "
            f"{result.new_posts} new"
        )
        if result.complete:
            message += " · end of Saved reached"
        else:
            message += " · next batch available"
        if self.connector.last_collection_warning:
            message += " · collection names unavailable (IDs preserved)"
        self.sync_status.setText(message)
        self.refresh(preserve_page=not self._sync_is_continuation)
        if self._sync_is_continuation:
            # Move to the last local page after a newly indexed checkpoint.
            total = self.service.count_saved(
                collection_id=self.collection_filter.currentData(),
                archive_filter=self.archive_filter.currentData() or "all",
            )
            if total:
                self._page_index = max(0, (total - 1) // self.PAGE_SIZE)
                self._render()
        self._update_sync_controls()

    def _sync_failed(self, message: str):
        self.sync_status.setText("Saved sync failed")
        QMessageBox.critical(self, "DTIV Saved", message)

    def _sync_thread_finished(self):
        if self._worker is not None:
            self._worker.deleteLater()
        if self._thread is not None:
            self._thread.deleteLater()
        self._worker = None
        self._thread = None
        self.sync_button.setEnabled(True)
        self._update_sync_controls()

    def _update_sync_controls(self):
        state = self.service.sync_state()
        busy = self._thread is not None
        self.sync_button.setEnabled(not busy)
        self.sync_next_button.setEnabled(not busy and bool(state.next_cursor) and not state.reached_end)
        if not busy and state.reached_end:
            self.sync_next_button.setToolTip("End of the indexed Instagram Saved feed reached.")
        else:
            self.sync_next_button.setToolTip("")


    def _open_preview(self, item: QListWidgetItem):
        post_id = int(item.data(self.ROLE_POST_ID))
        start_index = next(
            (index for index, row in enumerate(self.visible_rows) if row.post_id == post_id),
            0,
        )
        dialog = SavedPreviewDialog(
            self.visible_rows,
            self.thumbnail_root,
            start_index,
            self,
        )
        dialog.exec()

    def _checked_items(self) -> list[QListWidgetItem]:
        return [
            self.grid.item(index)
            for index in range(self.grid.count())
            if self.grid.item(index).checkState() == Qt.Checked
        ]

    def _selected_post_ids(self) -> list[int]:
        return [int(item.data(self.ROLE_POST_ID)) for item in self._checked_items()]

    def _check_state_changed(self, _item: QListWidgetItem):
        if self._rendering_items:
            return
        self._update_selection_state()
        self.grid.viewport().update()

    def _select_all_visible(self):
        self._rendering_items = True
        for index in range(self.grid.count()):
            self.grid.item(index).setCheckState(Qt.Checked)
        self._rendering_items = False
        self._update_selection_state()
        self.grid.viewport().update()

    def _invert_selection(self):
        self._rendering_items = True
        for index in range(self.grid.count()):
            item = self.grid.item(index)
            item.setCheckState(Qt.Unchecked if item.checkState() == Qt.Checked else Qt.Checked)
        self._rendering_items = False
        self._update_selection_state()
        self.grid.viewport().update()

    def _clear_selection(self):
        self._rendering_items = True
        for index in range(self.grid.count()):
            self.grid.item(index).setCheckState(Qt.Unchecked)
        self._rendering_items = False
        self._update_selection_state()
        self.grid.viewport().update()

    def _update_selection_state(self):
        count = len(self._checked_items())
        self.selection_summary.setText(f"{count} selected")
        has_selection = count > 0
        self.download_button.setEnabled(has_selection)
        self.download_to_button.setEnabled(has_selection)
        self.add_collection_button.setEnabled(has_selection)

    def _add_selected_to_collection(self):
        post_ids = self._selected_post_ids()
        if not post_ids:
            return
        collections = self.collection_service.list_collections()
        options = ["+ New Collection…"] + [row.name for row in collections]
        choice, ok = QInputDialog.getItem(
            self,
            "Add to DTIV Collection",
            f"Add {len(post_ids)} selected post(s) to:",
            options,
            0,
            False,
        )
        if not ok:
            return
        try:
            if choice == "+ New Collection…":
                name, created_ok = QInputDialog.getText(self, "New DTIV Collection", "Collection name:")
                if not created_ok:
                    return
                collection = self.collection_service.create(name)
            else:
                collection = next((row for row in collections if row.name == choice), None)
                if collection is None:
                    raise CollectionError("Collection was not found.")
            self.collection_service.add_posts(collection.id, post_ids)
        except CollectionError as exc:
            QMessageBox.warning(self, "DTIV Collections", str(exc))
            return
        self.sync_status.setText(f"{len(post_ids)} post(s) added to DTIV Collection: {collection.name}.")
        self.refresh()
        self.on_collections_changed()

    def _download_selected_to(self):
        selected = self._checked_items()
        if not selected:
            return
        folder = QFileDialog.getExistingDirectory(
            self,
            "Choose download destination",
            str(self.destination_service.effective_root()),
        )
        if not folder:
            return
        self._queue_selected(Path(folder).resolve())

    def _download_selected(self):
        self._queue_selected(self.destination_service.effective_root())

    def _queue_selected(self, destination_root: Path):
        selected = self._checked_items()
        if not selected:
            return
        queued = 0
        skipped = 0
        errors: list[str] = []
        for item in selected:
            if bool(item.data(self.ROLE_ARCHIVED)):
                skipped += 1
                continue
            url = str(item.data(self.ROLE_PERMALINK) or "")
            if not url:
                continue
            try:
                self.on_enqueue(url, destination_root)
                queued += 1
            except Exception as exc:
                errors.append(str(exc))
        message = f"{queued} post(s) added to the download queue → {destination_root}."
        if skipped:
            message += f" {skipped} already archived item(s) skipped."
        if errors:
            message += f" {len(errors)} error(s)."
        self.sync_status.setText(message)
