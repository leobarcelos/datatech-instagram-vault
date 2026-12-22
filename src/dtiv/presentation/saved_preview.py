from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QByteArray, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QKeyEvent, QPixmap
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSlider,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from dtiv.application.media_view import MediaViewItem


class MediaViewerDialog(QDialog):
    """Unified non-destructive media viewer for Saved, Collections and Library."""

    def __init__(
        self,
        rows,
        cache_root: Path | None,
        start_index: int,
        parent=None,
        fallback_cache_roots=None,
        title: str = "DTIV — Media Viewer",
    ):
        super().__init__(parent)
        self.rows = list(rows)
        self.cache_roots: list[Path] = []
        if cache_root is not None:
            self.cache_roots.append(Path(cache_root))
        for root in fallback_cache_roots or []:
            root = Path(root)
            if root not in self.cache_roots:
                self.cache_roots.append(root)

        self.post_index = max(0, min(start_index, len(self.rows) - 1)) if self.rows else 0
        self.media_index = 0
        self._source_pixmap: QPixmap | None = None
        self._active_reply: QNetworkReply | None = None
        self._image_request_token = 0

        self.setWindowTitle(title)
        self.setModal(True)
        self.resize(1120, 860)
        self.setMinimumSize(760, 600)
        self.setObjectName("mediaViewerDialog")

        self._network = QNetworkAccessManager(self)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(18, 18, 18, 18)
        outer.setSpacing(10)

        header = QHBoxLayout()
        self.identity = QLabel()
        self.identity.setObjectName("previewIdentity")
        self.post_counter = QLabel()
        self.post_counter.setObjectName("mutedText")
        header.addWidget(self.identity, 1)
        header.addWidget(self.post_counter)
        outer.addLayout(header)

        self.stack = QStackedWidget()

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setAlignment(Qt.AlignCenter)
        self.scroll.setFrameShape(QScrollArea.NoFrame)
        self.scroll.setObjectName("previewScroll")
        canvas = QWidget()
        canvas.setObjectName("previewCanvas")
        canvas_layout = QVBoxLayout(canvas)
        canvas_layout.setContentsMargins(10, 10, 10, 10)
        self.image = QLabel("Preview unavailable")
        self.image.setObjectName("previewImage")
        self.image.setAlignment(Qt.AlignCenter)
        self.image.setMinimumSize(420, 360)
        self.image.setWordWrap(True)
        canvas_layout.addWidget(self.image, 1)
        self.scroll.setWidget(canvas)
        self.stack.addWidget(self.scroll)

        self.video_panel = QWidget()
        video_layout = QVBoxLayout(self.video_panel)
        video_layout.setContentsMargins(0, 0, 0, 0)
        self.video = QVideoWidget()
        self.video.setMinimumSize(420, 360)
        video_layout.addWidget(self.video, 1)

        video_controls = QHBoxLayout()
        self.play_button = QPushButton("Play")
        self.position_slider = QSlider(Qt.Horizontal)
        self.position_slider.setRange(0, 1000)
        self.position_slider.setEnabled(False)
        self.volume_label = QLabel("Volume")
        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(75)
        self.volume_slider.setMaximumWidth(130)
        video_controls.addWidget(self.play_button)
        video_controls.addWidget(self.position_slider, 1)
        video_controls.addWidget(self.volume_label)
        video_controls.addWidget(self.volume_slider)
        video_layout.addLayout(video_controls)
        self.stack.addWidget(self.video_panel)
        outer.addWidget(self.stack, 1)

        media_nav = QHBoxLayout()
        self.previous_media_button = QPushButton("← Media")
        self.media_counter = QLabel("1 / 1")
        self.media_counter.setAlignment(Qt.AlignCenter)
        self.media_counter.setObjectName("summaryText")
        self.next_media_button = QPushButton("Media →")
        media_nav.addStretch(1)
        media_nav.addWidget(self.previous_media_button)
        media_nav.addWidget(self.media_counter)
        media_nav.addWidget(self.next_media_button)
        media_nav.addStretch(1)
        outer.addLayout(media_nav)

        self.caption = QLabel()
        self.caption.setObjectName("previewCaption")
        self.caption.setWordWrap(True)
        self.caption.setMaximumHeight(90)
        outer.addWidget(self.caption)

        actions = QHBoxLayout()
        self.previous_post_button = QPushButton("← Previous Post")
        self.next_post_button = QPushButton("Next Post →")
        self.original_button = QPushButton("Open Original")
        self.original_button.setProperty("role", "accentOutline")
        self.fullscreen_button = QPushButton("Fullscreen")
        self.fullscreen_button.setProperty("role", "accentOutline")
        self.close_button = QPushButton("Close")
        self.close_button.setProperty("role", "primary")
        actions.addWidget(self.previous_post_button)
        actions.addWidget(self.next_post_button)
        actions.addStretch(1)
        actions.addWidget(self.original_button)
        actions.addWidget(self.fullscreen_button)
        actions.addWidget(self.close_button)
        outer.addLayout(actions)

        self.audio = QAudioOutput(self)
        self.audio.setVolume(0.75)
        self.player = QMediaPlayer(self)
        self.player.setAudioOutput(self.audio)
        self.player.setVideoOutput(self.video)

        self.previous_media_button.clicked.connect(self._previous_media)
        self.next_media_button.clicked.connect(self._next_media)
        self.previous_post_button.clicked.connect(self._previous_post)
        self.next_post_button.clicked.connect(self._next_post)
        self.original_button.clicked.connect(self._open_original)
        self.fullscreen_button.clicked.connect(self._toggle_fullscreen)
        self.close_button.clicked.connect(self.accept)
        self.play_button.clicked.connect(self._toggle_play)
        self.volume_slider.valueChanged.connect(lambda value: self.audio.setVolume(value / 100.0))
        self.position_slider.sliderMoved.connect(self._seek)
        self.player.positionChanged.connect(self._player_position_changed)
        self.player.durationChanged.connect(self._player_duration_changed)
        self.player.playbackStateChanged.connect(self._playback_state_changed)

        self._show_current_post(reset_media=True)

    def _current_row(self):
        if not self.rows:
            return None
        return self.rows[self.post_index]

    def _current_media_items(self) -> tuple[MediaViewItem, ...]:
        row = self._current_row()
        if row is None:
            return ()
        items = tuple(getattr(row, "media_items", ()) or ())
        if items:
            return items
        preview_url = getattr(row, "preview_url", None)
        if preview_url:
            media_type = getattr(row, "media_type", "image")
            if media_type == "carousel":
                media_type = "image"
            return (MediaViewItem(1, media_type, preview_url=preview_url),)
        first_media_path = getattr(row, "first_media_path", None)
        if first_media_path:
            suffix = Path(first_media_path).suffix.lower()
            media_type = "video" if suffix in {".mp4", ".mov", ".m4v", ".webm", ".mkv"} else "image"
            return (MediaViewItem(1, media_type, local_path=first_media_path),)
        return ()

    def _show_current_post(self, *, reset_media: bool):
        row = self._current_row()
        if row is None:
            return
        if reset_media:
            self.media_index = 0
        items = self._current_media_items()
        if items:
            self.media_index = max(0, min(self.media_index, len(items) - 1))
        else:
            self.media_index = 0

        state = "ARCHIVED" if bool(getattr(row, "archived", False)) else "SAVED"
        media_type = getattr(row, "media_type", None)
        if media_type is None and hasattr(row, "media_summary"):
            media_type = row.media_summary
        kind = "Carousel" if media_type == "carousel" else str(media_type or "Media").title()
        declared_count = int(getattr(row, "media_count", 0) or len(items) or 1)
        self.identity.setText(
            f"@{row.username}   ·   {kind} · {declared_count}   ·   {state}"
        )
        self.post_counter.setText(f"Post {self.post_index + 1} / {len(self.rows)}")
        self.caption.setText(getattr(row, "caption", None) or "No caption available.")
        self.original_button.setEnabled(bool(getattr(row, "permalink", None)))
        self.previous_post_button.setEnabled(self.post_index > 0)
        self.next_post_button.setEnabled(self.post_index + 1 < len(self.rows))
        self._show_current_media()

    def _show_current_media(self):
        self._stop_media()
        items = self._current_media_items()
        row = self._current_row()
        if row is None:
            return

        if not items:
            self.media_counter.setText("0 / 0")
            self.previous_media_button.setEnabled(False)
            self.next_media_button.setEnabled(False)
            self.stack.setCurrentWidget(self.scroll)
            self._show_image_error("Preview unavailable for this post.")
            return

        item = items[self.media_index]
        self.media_counter.setText(f"{self.media_index + 1} / {len(items)}")
        self.previous_media_button.setEnabled(self.media_index > 0)
        self.next_media_button.setEnabled(self.media_index + 1 < len(items))

        if item.media_type.lower() == "video":
            self._show_video(item)
        else:
            self._show_image(item, row)

    def _show_image(self, item: MediaViewItem, row):
        self.stack.setCurrentWidget(self.scroll)
        pixmap = QPixmap()

        if item.local_path:
            candidate = Path(item.local_path)
            if candidate.exists():
                pixmap = QPixmap(str(candidate))

        if pixmap.isNull() and self.media_index == 0:
            for root in self.cache_roots:
                candidate = root / f"{row.shortcode}.jpg"
                if candidate.exists():
                    pixmap = QPixmap(str(candidate))
                    if not pixmap.isNull():
                        break

        if not pixmap.isNull():
            self._source_pixmap = pixmap
            self.image.setText("")
            self._rescale()
            return

        remote_url = item.preview_url or item.media_url
        if remote_url:
            self._source_pixmap = None
            self.image.setPixmap(QPixmap())
            self.image.setText("Loading preview…")
            self._load_remote_image(remote_url)
            return

        self._show_image_error("Preview unavailable for this media item.")

    def _load_remote_image(self, url: str):
        self._image_request_token += 1
        token = self._image_request_token
        if self._active_reply is not None:
            self._active_reply.abort()
            self._active_reply.deleteLater()
            self._active_reply = None
        request = QNetworkRequest(QUrl(url))
        request.setRawHeader(b"User-Agent", b"Mozilla/5.0")
        reply = self._network.get(request)
        self._active_reply = reply

        def finished():
            if self._active_reply is reply:
                self._active_reply = None
            if token != self._image_request_token:
                reply.deleteLater()
                return
            if reply.error() == QNetworkReply.NoError:
                data: QByteArray = reply.readAll()
                pixmap = QPixmap()
                if pixmap.loadFromData(data):
                    self._source_pixmap = pixmap
                    self.image.setText("")
                    self._rescale()
                else:
                    self._show_image_error("The remote preview could not be decoded.")
            else:
                self._show_image_error("Remote preview unavailable. The Instagram URL may have expired.")
            reply.deleteLater()

        reply.finished.connect(finished)

    def _show_image_error(self, text: str):
        self._source_pixmap = None
        self.image.setPixmap(QPixmap())
        self.image.setText(text)

    def _show_video(self, item: MediaViewItem):
        self.stack.setCurrentWidget(self.video_panel)
        source = None
        if item.local_path and Path(item.local_path).exists():
            source = QUrl.fromLocalFile(str(Path(item.local_path).resolve()))
        elif item.media_url:
            source = QUrl(item.media_url)

        if source is None or source.isEmpty():
            self.stack.setCurrentWidget(self.scroll)
            self._show_image_error(
                "Video source unavailable. Resync this Saved post or archive it locally to play it here."
            )
            return

        self.player.setSource(source)
        self.position_slider.setEnabled(True)
        self.play_button.setEnabled(True)
        self.play_button.setText("Play")

    def _stop_media(self):
        self._image_request_token += 1
        if self._active_reply is not None:
            self._active_reply.abort()
            self._active_reply.deleteLater()
            self._active_reply = None
        self.player.stop()
        self.player.setSource(QUrl())
        self.position_slider.setValue(0)
        self.position_slider.setEnabled(False)
        self.play_button.setText("Play")
        self.play_button.setEnabled(False)

    def _toggle_play(self):
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def _playback_state_changed(self, state):
        self.play_button.setText("Pause" if state == QMediaPlayer.PlaybackState.PlayingState else "Play")

    def _player_position_changed(self, position: int):
        duration = self.player.duration()
        if duration > 0 and not self.position_slider.isSliderDown():
            self.position_slider.setValue(int(position * 1000 / duration))

    def _player_duration_changed(self, duration: int):
        self.position_slider.setEnabled(duration > 0)

    def _seek(self, slider_value: int):
        duration = self.player.duration()
        if duration > 0:
            self.player.setPosition(int(duration * slider_value / 1000))

    def _rescale(self):
        if self._source_pixmap is None or self._source_pixmap.isNull():
            return
        viewport = self.scroll.viewport().size()
        target_w = max(320, viewport.width() - 30)
        target_h = max(300, viewport.height() - 30)
        self.image.setPixmap(
            self._source_pixmap.scaled(
                target_w,
                target_h,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
        )

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.stack.currentWidget() is self.scroll:
            self._rescale()

    def _previous_media(self):
        if self.media_index > 0:
            self.media_index -= 1
            self._show_current_media()

    def _next_media(self):
        if self.media_index + 1 < len(self._current_media_items()):
            self.media_index += 1
            self._show_current_media()

    def _previous_post(self):
        if self.post_index > 0:
            self.post_index -= 1
            self._show_current_post(reset_media=True)

    def _next_post(self):
        if self.post_index + 1 < len(self.rows):
            self.post_index += 1
            self._show_current_post(reset_media=True)

    def _toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
            self.fullscreen_button.setText("Fullscreen")
        else:
            self.showFullScreen()
            self.fullscreen_button.setText("Exit Fullscreen")

    def _open_original(self):
        row = self._current_row()
        if row is not None and getattr(row, "permalink", None):
            QDesktopServices.openUrl(QUrl(row.permalink))

    def keyPressEvent(self, event: QKeyEvent):
        if event.key() == Qt.Key_Escape:
            self.reject()
            return
        if event.key() == Qt.Key_Left:
            self._previous_media()
            return
        if event.key() == Qt.Key_Right:
            self._next_media()
            return
        if event.key() == Qt.Key_Up:
            self._previous_post()
            return
        if event.key() == Qt.Key_Down:
            self._next_post()
            return
        if event.key() == Qt.Key_F:
            self._toggle_fullscreen()
            return
        if event.key() == Qt.Key_Home:
            self.media_index = 0
            self._show_current_media()
            return
        if event.key() == Qt.Key_End:
            items = self._current_media_items()
            if items:
                self.media_index = len(items) - 1
                self._show_current_media()
            return
        if event.key() == Qt.Key_Space and self.stack.currentWidget() is self.video_panel:
            self._toggle_play()
            return
        super().keyPressEvent(event)

    def done(self, result: int):
        self._stop_media()
        super().done(result)


# Compatibility alias for the dev.5 callers and external imports.
SavedPreviewDialog = MediaViewerDialog
