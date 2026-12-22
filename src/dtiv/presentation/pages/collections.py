from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QByteArray, QSize, Qt, QUrl
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QComboBox,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from dtiv.application.collection_service import CollectionError, CollectionPostRow, CollectionRow, CollectionService
from dtiv.application.download_destination import DownloadDestinationService
from dtiv.application.thumbnail_service import ThumbnailService
from dtiv.presentation.saved_preview import SavedPreviewDialog


class CollectionsPage(QWidget):
    """Editable local DTIV Collections with visual member browsing and queue actions."""

    ROLE_POST_ID = Qt.UserRole
    ROLE_PERMALINK = Qt.UserRole + 1
    ROLE_ARCHIVED = Qt.UserRole + 2
    ROLE_SHORTCODE = Qt.UserRole + 3

    def __init__(
        self,
        service: CollectionService,
        destination_service: DownloadDestinationService,
        on_enqueue,
        thumbnail_service: ThumbnailService,
        thumbnail_root: Path,
    ):
        super().__init__()
        self.service = service
        self.destination_service = destination_service
        self.on_enqueue = on_enqueue
        self.thumbnail_service = thumbnail_service
        self.thumbnail_root = thumbnail_root / "collections"
        self.thumbnail_root.mkdir(parents=True, exist_ok=True)
        self.collections: list[CollectionRow] = []
        self.post_rows: list[CollectionPostRow] = []
        self._all_post_rows: list[CollectionPostRow] = []
        self._network = QNetworkAccessManager(self)
        self._network.finished.connect(self._thumbnail_finished)
        self._pending_replies: dict[QNetworkReply, QListWidgetItem] = {}

        outer = QVBoxLayout(self)
        title = QLabel("Collections")
        title.setObjectName("pageTitle")
        outer.addWidget(title)

        note = QLabel(
            "DTIV Collections are local and editable. Only posts assigned to the selected Collection are shown. "
            "Select Saved posts and add them to a Collection, then queue downloads from here whenever you need them."
        )
        note.setObjectName("mutedText")
        note.setWordWrap(True)
        outer.addWidget(note)

        body = QHBoxLayout()
        outer.addLayout(body, 1)

        left = QVBoxLayout()
        left.addWidget(QLabel("DTIV Collections"))
        self.collection_list = QListWidget()
        self.collection_list.currentRowChanged.connect(self._collection_changed)
        left.addWidget(self.collection_list, 1)

        collection_actions = QHBoxLayout()
        self.new_button = QPushButton("New")
        self.new_button.setProperty("role", "accentOutline")
        self.rename_button = QPushButton("Rename")
        self.delete_button = QPushButton("Delete")
        self.delete_button.setProperty("role", "danger")
        collection_actions.addWidget(self.new_button)
        collection_actions.addWidget(self.rename_button)
        collection_actions.addWidget(self.delete_button)
        left.addLayout(collection_actions)
        body.addLayout(left, 1)

        right = QVBoxLayout()
        self.collection_title = QLabel("Select a Collection")
        self.collection_title.setObjectName("sectionTitle")
        right.addWidget(self.collection_title)

        self.collection_summary = QLabel("")
        self.collection_summary.setObjectName("summaryText")
        right.addWidget(self.collection_summary)

        filters = QHBoxLayout()
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search username or shortcode…")
        self.media_filter = QComboBox()
        for label, value in (("All media", "all"), ("Images", "image"), ("Videos / Reels", "video"), ("Carousels", "carousel")):
            self.media_filter.addItem(label, value)
        self.archive_filter = QComboBox()
        for label, value in (("All states", "all"), ("Saved only", "saved"), ("Archived only", "archived")):
            self.archive_filter.addItem(label, value)
        filters.addWidget(self.search_box, 1)
        filters.addWidget(self.media_filter)
        filters.addWidget(self.archive_filter)
        right.addLayout(filters)

        self.grid = QListWidget()
        self.grid.setObjectName("collectionGrid")
        self.grid.setViewMode(QListWidget.IconMode)
        self.grid.setResizeMode(QListWidget.Adjust)
        self.grid.setMovement(QListWidget.Static)
        self.grid.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.grid.setIconSize(QSize(176, 176))
        self.grid.setGridSize(QSize(220, 260))
        self.grid.setWordWrap(True)
        self.grid.setSpacing(8)
        right.addWidget(self.grid, 1)

        post_actions = QHBoxLayout()
        self.select_all_button = QPushButton("Select All Visible")
        self.clear_button = QPushButton("Clear Selection")
        self.remove_button = QPushButton("Remove Selected")
        self.remove_button.setProperty("role", "danger")
        self.download_to_button = QPushButton("Download To…")
        self.download_button = QPushButton("Add to Queue")
        self.download_button.setProperty("role", "primary")
        post_actions.addWidget(self.select_all_button)
        post_actions.addWidget(self.clear_button)
        post_actions.addWidget(self.remove_button)
        post_actions.addStretch(1)
        post_actions.addWidget(self.download_to_button)
        post_actions.addWidget(self.download_button)
        right.addLayout(post_actions)
        body.addLayout(right, 3)

        self.new_button.clicked.connect(self._create)
        self.rename_button.clicked.connect(self._rename)
        self.delete_button.clicked.connect(self._delete)
        self.remove_button.clicked.connect(self._remove_selected)
        self.select_all_button.clicked.connect(self.grid.selectAll)
        self.clear_button.clicked.connect(self.grid.clearSelection)
        self.download_button.clicked.connect(self._download_selected)
        self.download_to_button.clicked.connect(self._download_selected_to)
        self.grid.itemDoubleClicked.connect(self._open_preview)
        self.search_box.textChanged.connect(self._apply_post_filters)
        self.media_filter.currentIndexChanged.connect(self._apply_post_filters)
        self.archive_filter.currentIndexChanged.connect(self._apply_post_filters)

        self.refresh()

    def refresh(self):
        selected_id = self._current_collection().id if self._current_collection() else None
        self.collections = self.service.list_collections()
        self.collection_list.clear()
        selected_row = -1
        for index, collection in enumerate(self.collections):
            item = QListWidgetItem(f"{collection.name}  ({collection.post_count})")
            item.setData(Qt.UserRole, collection.id)
            self.collection_list.addItem(item)
            if collection.id == selected_id:
                selected_row = index
        if selected_row >= 0:
            self.collection_list.setCurrentRow(selected_row)
        elif self.collections:
            self.collection_list.setCurrentRow(0)
        else:
            self._render_posts(None)
        self._update_buttons()

    def _current_collection(self) -> CollectionRow | None:
        index = self.collection_list.currentRow() if hasattr(self, "collection_list") else -1
        if 0 <= index < len(self.collections):
            return self.collections[index]
        return None

    def _collection_changed(self, _row: int):
        self._render_posts(self._current_collection())
        self._update_buttons()

    def _render_posts(self, collection: CollectionRow | None):
        for reply in list(self._pending_replies):
            reply.abort()
        self._pending_replies.clear()
        self.grid.clear()

        self._all_post_rows = self.service.list_posts_for_collection(collection.id) if collection else []
        self._apply_post_filters(render=False)
        for post in self.post_rows:
            kind = "Carousel" if post.media_type == "carousel" else post.media_type.title()
            state = "ARCHIVED" if post.archived else "SAVED"
            text = f"@{post.username}\n{kind} · {post.media_count}\n[{state}]"
            item = QListWidgetItem(text)
            item.setTextAlignment(Qt.AlignHCenter | Qt.AlignTop)
            item.setData(self.ROLE_POST_ID, post.post_id)
            item.setData(self.ROLE_PERMALINK, post.permalink)
            item.setData(self.ROLE_ARCHIVED, post.archived)
            item.setData(self.ROLE_SHORTCODE, post.shortcode)
            self.grid.addItem(item)
            self._load_thumbnail(item, post)

        if collection:
            archived = sum(1 for row in self.post_rows if row.archived)
            pending = len(self.post_rows) - archived
            self.collection_title.setText(collection.name)
            self.collection_summary.setText(
                f"{len(self.post_rows)} post(s) · {pending} ready to download · {archived} archived"
            )
        else:
            self.collection_title.setText("Create a DTIV Collection to begin")
            self.collection_summary.setText("Add posts from Saved → Add to Collection…")

    def _apply_post_filters(self, *_args, render: bool = True):
        query = self.search_box.text().strip().lower() if hasattr(self, "search_box") else ""
        media = self.media_filter.currentData() if hasattr(self, "media_filter") else "all"
        archive = self.archive_filter.currentData() if hasattr(self, "archive_filter") else "all"
        rows = []
        for post in self._all_post_rows:
            if query and query not in post.username.lower() and query not in post.shortcode.lower():
                continue
            if media == "image" and post.media_type != "image":
                continue
            if media == "video" and post.media_type not in {"video", "reel"}:
                continue
            if media == "carousel" and post.media_type != "carousel":
                continue
            if archive == "saved" and post.archived:
                continue
            if archive == "archived" and not post.archived:
                continue
            rows.append(post)
        self.post_rows = rows
        if render:
            self._rerender_filtered_posts()

    def _rerender_filtered_posts(self):
        for reply in list(self._pending_replies):
            reply.abort()
        self._pending_replies.clear()
        self.grid.clear()
        for post in self.post_rows:
            kind = "Carousel" if post.media_type == "carousel" else post.media_type.title()
            state = "ARCHIVED" if post.archived else "SAVED"
            text = f"@{post.username}\n{kind} · {post.media_count}\n[{state}]"
            item = QListWidgetItem(text)
            item.setTextAlignment(Qt.AlignHCenter | Qt.AlignTop)
            item.setData(self.ROLE_POST_ID, post.post_id)
            item.setData(self.ROLE_PERMALINK, post.permalink)
            item.setData(self.ROLE_ARCHIVED, post.archived)
            item.setData(self.ROLE_SHORTCODE, post.shortcode)
            self.grid.addItem(item)
            self._load_thumbnail(item, post)
        collection = self._current_collection()
        if collection:
            archived = sum(1 for row in self.post_rows if row.archived)
            pending = len(self.post_rows) - archived
            suffix = f" · filtered from {len(self._all_post_rows)}" if len(self.post_rows) != len(self._all_post_rows) else ""
            self.collection_summary.setText(f"{len(self.post_rows)} post(s) · {pending} ready to download · {archived} archived{suffix}")
        self._update_buttons()

    def _load_thumbnail(self, item: QListWidgetItem, post: CollectionPostRow):
        cache = self.thumbnail_root / f"{post.shortcode}.jpg"
        saved_cache = self.thumbnail_root.parent / "saved" / f"{post.shortcode}.jpg"
        for candidate in (cache, saved_cache):
            if candidate.exists():
                pixmap = QPixmap(str(candidate))
                if not pixmap.isNull():
                    item.setIcon(QIcon(pixmap))
                    return

        if post.first_media_path:
            thumb = self.thumbnail_service.get_or_create(post.first_media_path, f"collection_{post.shortcode}")
            if thumb is not None:
                pixmap = QPixmap(str(thumb))
                if not pixmap.isNull():
                    item.setIcon(QIcon(pixmap))
                    return

        if not post.preview_url:
            item.setIcon(self._placeholder_icon())
            return

        request = QNetworkRequest(QUrl(post.preview_url))
        request.setRawHeader(b"User-Agent", b"Mozilla/5.0")
        reply = self._network.get(request)
        reply.setProperty("dtiv_shortcode", post.shortcode)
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
                    item.setIcon(QIcon(pixmap))
                except RuntimeError:
                    pass
        reply.deleteLater()

    @staticmethod
    def _placeholder_icon() -> QIcon:
        pixmap = QPixmap(176, 176)
        pixmap.fill(Qt.transparent)
        return QIcon(pixmap)

    def _open_preview(self, item: QListWidgetItem):
        post_id = int(item.data(self.ROLE_POST_ID))
        start_index = next(
            (index for index, row in enumerate(self.post_rows) if row.post_id == post_id),
            0,
        )
        dialog = SavedPreviewDialog(
            self.post_rows,
            self.thumbnail_root,
            start_index,
            self,
            fallback_cache_roots=[self.thumbnail_root.parent / "saved"],
        )
        dialog.setWindowTitle("DTIV — Collection Preview")
        dialog.exec()

    def _selected_post_ids(self) -> list[int]:
        return [int(item.data(self.ROLE_POST_ID)) for item in self.grid.selectedItems()]

    def _download_selected(self):
        self._queue_selected(self.destination_service.effective_root())

    def _download_selected_to(self):
        if not self.grid.selectedItems():
            return
        folder = QFileDialog.getExistingDirectory(
            self,
            "Choose download destination",
            str(self.destination_service.effective_root()),
        )
        if not folder:
            return
        self._queue_selected(Path(folder).resolve())

    def _queue_selected(self, destination_root: Path):
        selected = self.grid.selectedItems()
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
            except Exception as exc:  # UI boundary: report any enqueue error without losing the rest.
                errors.append(str(exc))

        message = f"{queued} post(s) added to the download queue → {destination_root}."
        if skipped:
            message += f" {skipped} already archived item(s) skipped."
        if errors:
            message += f" {len(errors)} error(s)."
        self.collection_summary.setText(message)

    def _create(self):
        name, ok = QInputDialog.getText(self, "New DTIV Collection", "Collection name:")
        if not ok:
            return
        try:
            created = self.service.create(name)
        except CollectionError as exc:
            QMessageBox.warning(self, "DTIV", str(exc))
            return
        self.refresh()
        for index, collection in enumerate(self.collections):
            if collection.id == created.id:
                self.collection_list.setCurrentRow(index)
                break

    def _rename(self):
        collection = self._current_collection()
        if collection is None:
            return
        name, ok = QInputDialog.getText(
            self, "Rename DTIV Collection", "Collection name:", text=collection.name
        )
        if not ok:
            return
        try:
            self.service.rename(collection.id, name)
        except CollectionError as exc:
            QMessageBox.warning(self, "DTIV", str(exc))
            return
        self.refresh()

    def _delete(self):
        collection = self._current_collection()
        if collection is None:
            return
        answer = QMessageBox.question(
            self,
            "Delete DTIV Collection",
            f'Delete "{collection.name}"?\n\nNo Saved references or archived files will be deleted.',
        )
        if answer != QMessageBox.Yes:
            return
        self.service.delete(collection.id)
        self.refresh()

    def _remove_selected(self):
        collection = self._current_collection()
        post_ids = self._selected_post_ids()
        if collection is None or not post_ids:
            return
        self.service.remove_posts(collection.id, post_ids)
        selected_id = collection.id
        self.refresh()
        for index, value in enumerate(self.collections):
            if value.id == selected_id:
                self.collection_list.setCurrentRow(index)
                break

    def _update_buttons(self):
        enabled = self._current_collection() is not None
        has_posts = enabled and bool(self.post_rows)
        self.rename_button.setEnabled(enabled)
        self.delete_button.setEnabled(enabled)
        self.remove_button.setEnabled(has_posts)
        self.select_all_button.setEnabled(has_posts)
        self.clear_button.setEnabled(has_posts)
        self.download_button.setEnabled(has_posts)
        self.download_to_button.setEnabled(has_posts)
