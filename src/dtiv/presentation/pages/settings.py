from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFileDialog, QFormLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from dtiv.application.download_destination import DownloadDestinationService
from dtiv.infrastructure.ffmpeg import FFmpegInfo
from dtiv.infrastructure.paths import AppPaths


class SettingsPage(QWidget):
    def __init__(self, paths: AppPaths, ffmpeg_info: FFmpegInfo, destination_service: DownloadDestinationService):
        super().__init__()
        self.paths = paths
        self.ffmpeg_info = ffmpeg_info
        self.destination_service = destination_service
        layout = QVBoxLayout(self)

        title = QLabel("Settings")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        description = QLabel(
            "Local DTIV storage paths, default download destination and runtime diagnostics."
        )
        description.setWordWrap(True)
        description.setObjectName("mutedText")
        layout.addWidget(description)

        form = QFormLayout()
        for label, value in (
            ("Data root", paths.root),
            ("Built-in Library", paths.library),
            ("Database", paths.database / "dtiv.sqlite"),
            ("Thumbnails", paths.thumbnails),
            ("Cache", paths.cache),
            ("Logs", paths.logs),
            ("Backups", paths.backups),
        ):
            field = QLabel(str(value))
            field.setTextInteractionFlags(Qt.TextSelectableByMouse)
            field.setWordWrap(True)
            form.addRow(label, field)

        self.default_destination = QLabel("")
        self.default_destination.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.default_destination.setWordWrap(True)
        form.addRow("Default download destination", self.default_destination)

        ffmpeg_status = "Available" if ffmpeg_info.available else "Unavailable"
        if ffmpeg_info.available:
            ffmpeg_status += f" ({ffmpeg_info.source})"
        status_field = QLabel(ffmpeg_status)
        status_field.setTextInteractionFlags(Qt.TextSelectableByMouse)
        form.addRow("FFmpeg", status_field)

        ffmpeg_path = QLabel(ffmpeg_info.executable or "Not found")
        ffmpeg_path.setTextInteractionFlags(Qt.TextSelectableByMouse)
        ffmpeg_path.setWordWrap(True)
        form.addRow("FFmpeg executable", ffmpeg_path)

        if ffmpeg_info.version:
            ffmpeg_version = QLabel(ffmpeg_info.version)
            ffmpeg_version.setTextInteractionFlags(Qt.TextSelectableByMouse)
            ffmpeg_version.setWordWrap(True)
            form.addRow("FFmpeg version", ffmpeg_version)

        layout.addLayout(form)

        destination_actions = QHBoxLayout()
        choose_default = QPushButton("Choose Default Download Folder…")
        choose_default.setProperty("role", "accentOutline")
        reset_default = QPushButton("Reset to DTIV Library")
        open_default = QPushButton("Open Default Destination")
        choose_default.clicked.connect(self._choose_default)
        reset_default.clicked.connect(self._reset_default)
        open_default.clicked.connect(lambda: self._open(self.destination_service.effective_root()))
        destination_actions.addWidget(choose_default)
        destination_actions.addWidget(reset_default)
        destination_actions.addWidget(open_default)
        destination_actions.addStretch(1)
        layout.addLayout(destination_actions)

        actions = QHBoxLayout()
        open_library = QPushButton("Open Built-in Library")
        open_data = QPushButton("Open DTIV Data Folder")
        open_library.clicked.connect(lambda: self._open(paths.library))
        open_data.clicked.connect(lambda: self._open(paths.root))
        actions.addWidget(open_library)
        actions.addWidget(open_data)
        actions.addStretch(1)
        layout.addLayout(actions)
        layout.addStretch(1)
        self.refresh_destination()

    def refresh_destination(self):
        config = self.destination_service.get()
        suffix = " (DTIV Library)" if config.using_builtin_library else " (custom default)"
        self.default_destination.setText(str(config.default_root) + suffix)

    def _choose_default(self):
        selected = QFileDialog.getExistingDirectory(
            self,
            "Choose default download destination",
            str(self.destination_service.effective_root()),
        )
        if selected:
            self.destination_service.set_default_root(selected)
            self.refresh_destination()

    def _reset_default(self):
        self.destination_service.reset_to_builtin()
        self.refresh_destination()

    @staticmethod
    def _open(path: Path):
        path.mkdir(parents=True, exist_ok=True)
        if sys.platform.startswith("win"):
            os.startfile(str(path))  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path)])
