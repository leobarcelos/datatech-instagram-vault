from __future__ import annotations

import os
import subprocess
import sys
import importlib.util
import shutil
import platform
from datetime import datetime, timezone
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QGroupBox,
    QComboBox,
    QVBoxLayout,
    QWidget,
)

from dtiv.application.download_destination import DownloadDestinationService
from dtiv.application.storage_manager import StorageManager
from dtiv.infrastructure.ffmpeg import FFmpegInfo
from dtiv.infrastructure.paths import AppPaths
from dtiv.mobile.access import MobileAccessConfig
from dtiv.mobile.server import MobileAccessServer


class SettingsPage(QWidget):
    def __init__(
        self,
        paths: AppPaths,
        ffmpeg_info: FFmpegInfo,
        destination_service: DownloadDestinationService,
        mobile_config: MobileAccessConfig | None = None,
        mobile_server: MobileAccessServer | None = None,
    ):
        super().__init__()
        self.paths = paths
        self.ffmpeg_info = ffmpeg_info
        self.destination_service = destination_service
        self.mobile_config = mobile_config
        self.mobile_server = mobile_server
        self.storage_manager = StorageManager(paths)
        layout = QVBoxLayout(self)

        title = QLabel("Settings")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        description = QLabel(
            "Local DTIV storage paths, default download destination, runtime diagnostics and Mobile Access."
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

        self._build_storage(layout)
        self._build_diagnostics(layout)

        if self.mobile_config is not None and self.mobile_server is not None:
            self._build_mobile_access(layout)

        layout.addStretch(1)
        self.refresh_destination()


    def _build_storage(self, layout: QVBoxLayout) -> None:
        heading = QLabel("Storage / Cache")
        heading.setObjectName("sectionTitle")
        layout.addWidget(heading)
        note = QLabel("Cache and thumbnails are regenerable. Reference Previews are persistent and protected from cache-cleaning actions.")
        note.setWordWrap(True)
        note.setObjectName("mutedText")
        layout.addWidget(note)

        form = QFormLayout()
        self.thumbnail_size = QLabel("")
        self.cache_size = QLabel("")
        self.reference_preview_size = QLabel("")
        self.volume_status = QLabel("")
        self.volume_status.setWordWrap(True)
        form.addRow("Thumbnail cache", self.thumbnail_size)
        form.addRow("Temporary cache", self.cache_size)
        form.addRow("Reference Previews", self.reference_preview_size)
        form.addRow("Storage volumes", self.volume_status)
        layout.addLayout(form)

        row = QHBoxLayout()
        clear_thumbs = QPushButton("Clear Thumbnail Cache")
        clear_temp = QPushButton("Clear Temporary Cache")
        clean_orphans = QPushButton("Clean Orphaned Cache")
        choose_volume = QPushButton("Set External Archive Volume…")
        clear_thumbs.clicked.connect(lambda: self._clear_storage("thumbnails"))
        clear_temp.clicked.connect(lambda: self._clear_storage("cache"))
        clean_orphans.clicked.connect(lambda: self._clear_storage("orphans"))
        choose_volume.clicked.connect(self._choose_external_volume)
        for button in (clear_thumbs, clear_temp, clean_orphans, choose_volume):
            row.addWidget(button)
        row.addStretch(1)
        layout.addLayout(row)
        self.refresh_storage()

    def refresh_storage(self) -> None:
        sizes = self.storage_manager.sizes()
        fmt = self.storage_manager.format_bytes
        self.thumbnail_size.setText(fmt(sizes["thumbnails"]))
        self.cache_size.setText(fmt(sizes["cache"]))
        self.reference_preview_size.setText(fmt(sizes["reference_previews"]) + " (protected)")
        self.volume_status.setText(" · ".join(
            f"{v.name}: {'ONLINE' if v.online else 'OFFLINE'} ({v.mount_path})"
            for v in self.storage_manager.volumes()
        ))

    def _clear_storage(self, kind: str) -> None:
        labels = {
            "thumbnails": "thumbnail cache",
            "cache": "temporary cache",
            "orphans": "orphaned cache files",
        }
        answer = QMessageBox.question(self, "DTIV Storage", f"Remove {labels[kind]}? Saved, Collections, Library, metadata and Reference Previews are unaffected.")
        if answer != QMessageBox.Yes:
            return
        if kind == "thumbnails":
            freed = self.storage_manager.clear_thumbnail_cache()
        elif kind == "cache":
            freed = self.storage_manager.clear_temporary_cache()
        else:
            freed = self.storage_manager.clean_orphaned_cache()
        QMessageBox.information(self, "DTIV Storage", f"Freed {self.storage_manager.format_bytes(freed)}.")
        self.refresh_storage()

    def _choose_external_volume(self) -> None:
        selected = QFileDialog.getExistingDirectory(self, "Choose external DTIV archive volume")
        if selected:
            self.storage_manager.set_external_volume(selected)
            self.refresh_storage()

    def _build_diagnostics(self, layout: QVBoxLayout) -> None:
        heading = QLabel("Diagnostics")
        heading.setObjectName("sectionTitle")
        layout.addWidget(heading)
        self.diagnostics_label = QLabel("")
        self.diagnostics_label.setWordWrap(True)
        self.diagnostics_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addWidget(self.diagnostics_label)
        row = QHBoxLayout()
        button = QPushButton("Run Diagnostics")
        button.setProperty("role", "accentOutline")
        export = QPushButton("Export Diagnostic Report…")
        button.clicked.connect(self.refresh_diagnostics)
        export.clicked.connect(self._export_diagnostics)
        row.addWidget(button)
        row.addWidget(export)
        row.addStretch(1)
        layout.addLayout(row)
        self.refresh_diagnostics()

    def refresh_diagnostics(self) -> None:
        firefox = shutil.which("firefox") or shutil.which("firefox.exe")
        gallery = importlib.util.find_spec("gallery_dl") is not None
        ytdlp = importlib.util.find_spec("yt_dlp") is not None
        db_path = self.paths.database / "dtiv.sqlite"
        try:
            writable = os.access(self.paths.root, os.W_OK)
        except OSError:
            writable = False
        mobile = "running" if self.mobile_server is not None and self.mobile_server.running else "stopped"
        discovery = (
            "advertising" if self.mobile_server is not None and self.mobile_server.discovery_running
            else (f"unavailable: {self.mobile_server.discovery_error}" if self.mobile_server is not None and self.mobile_server.discovery_error else "stopped")
        )
        lines = [
            f"DTIV version: 0.2.0-test.4",
            f"Generated: {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
            f"OS: {platform.platform()}",
            f"Python: {platform.python_version()}",
            f"Firefox: {'FOUND' if firefox else 'not found in PATH (profile connector may still work)'}",
            f"gallery-dl: {'OK' if gallery else 'MISSING'}",
            f"yt-dlp: {'OK' if ytdlp else 'MISSING'}",
            f"FFmpeg: {'OK' if self.ffmpeg_info.available else 'MISSING'}",
            f"Database: {'OK' if db_path.exists() else 'not created yet'} — {db_path}",
            f"Data root writable: {'YES' if writable else 'NO'}",
            f"Mobile Access: {mobile}",
            f"Bonjour/mDNS: {discovery}",
        ]
        self._diagnostic_lines = lines
        self.diagnostics_label.setText("\n".join(lines))

    def _export_diagnostics(self) -> None:
        self.refresh_diagnostics()
        default = self.paths.logs / "DTIV-diagnostics.txt"
        selected, _ = QFileDialog.getSaveFileName(self, "Export DTIV Diagnostic Report", str(default), "Text files (*.txt)")
        if not selected:
            return
        report = "DataTech Instagram Vault — Diagnostic Report\n" + "=" * 48 + "\n" + "\n".join(self._diagnostic_lines) + "\n"
        Path(selected).write_text(report, encoding="utf-8")
        QMessageBox.information(self, "DTIV Diagnostics", f"Diagnostic report exported to:\n{selected}")

    def _build_mobile_access(self, layout: QVBoxLayout) -> None:
        heading = QLabel("Mobile Access — API v1")
        heading.setObjectName("sectionTitle")
        layout.addWidget(heading)

        note = QLabel(
            "Makes this Windows DTIV available to a paired iPad/iPhone client on the local network. "
            "The desktop remains the source of truth; the SQLite database is never shared directly."
        )
        note.setWordWrap(True)
        note.setObjectName("mutedText")
        layout.addWidget(note)

        mobile_form = QFormLayout()
        self.mobile_status = QLabel("")
        self.mobile_endpoint = QLabel("")
        self.mobile_endpoint.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.mobile_devices = QLabel("")
        self.mobile_device_selector = QComboBox()
        self.mobile_device_selector.setMinimumWidth(260)
        self.mobile_pairing = QLabel("Not generated")
        self.mobile_pairing.setTextInteractionFlags(Qt.TextSelectableByMouse)

        self.mobile_port = QSpinBox()
        self.mobile_port.setRange(1024, 65535)
        self.mobile_port.setValue(self.mobile_config.port())
        self.mobile_port.setMaximumWidth(120)

        mobile_form.addRow("Status", self.mobile_status)
        mobile_form.addRow("Local endpoint", self.mobile_endpoint)
        mobile_form.addRow("Port", self.mobile_port)
        mobile_form.addRow("Paired devices", self.mobile_devices)
        mobile_form.addRow("Device", self.mobile_device_selector)
        mobile_form.addRow("Pairing code", self.mobile_pairing)
        layout.addLayout(mobile_form)

        row = QHBoxLayout()
        self.mobile_toggle = QPushButton("")
        self.mobile_toggle.setProperty("role", "accentOutline")
        pair = QPushButton("Pair New Device")
        revoke_selected = QPushButton("Revoke Selected Device")
        revoke = QPushButton("Revoke All Devices")
        self.mobile_toggle.clicked.connect(self._toggle_mobile_access)
        pair.clicked.connect(self._pair_device)
        revoke_selected.clicked.connect(self._revoke_selected_device)
        revoke.clicked.connect(self._revoke_all_devices)
        self.mobile_port.valueChanged.connect(self._mobile_port_changed)
        row.addWidget(self.mobile_toggle)
        row.addWidget(pair)
        row.addWidget(revoke_selected)
        row.addWidget(revoke)
        row.addStretch(1)
        layout.addLayout(row)

        timer = QTimer(self)
        timer.timeout.connect(self.refresh_mobile_access)
        timer.start(1500)
        self._mobile_timer = timer
        self.refresh_mobile_access()

    def refresh_mobile_access(self) -> None:
        if self.mobile_config is None or self.mobile_server is None:
            return
        running = self.mobile_server.running
        enabled = self.mobile_config.enabled()
        if self.mobile_server.last_error:
            text = f"Error: {self.mobile_server.last_error}"
        elif running:
            if self.mobile_server.discovery_running:
                text = "Running — local network + Bonjour discovery"
            elif self.mobile_server.discovery_error:
                text = f"Running — Bonjour unavailable ({self.mobile_server.discovery_error})"
            else:
                text = "Running — local network only"
        elif enabled:
            text = "Enabled, not running"
        else:
            text = "Disabled"
        self.mobile_status.setText(text)
        self.mobile_endpoint.setText(self.mobile_config.endpoint() if running else "—")
        devices = self.mobile_config.list_devices()
        self.mobile_devices.setText(str(len(devices)))
        current_device = self.mobile_device_selector.currentData() if self.mobile_device_selector.count() else None
        self.mobile_device_selector.blockSignals(True)
        self.mobile_device_selector.clear()
        if not devices:
            self.mobile_device_selector.addItem("No paired devices", None)
        else:
            selected_index = 0
            for index, device in enumerate(devices):
                last_seen = device.last_seen_at or "never"
                self.mobile_device_selector.addItem(f"{device.name} · last seen {last_seen}", device.device_id)
                if device.device_id == current_device:
                    selected_index = index
            self.mobile_device_selector.setCurrentIndex(selected_index)
        self.mobile_device_selector.blockSignals(False)
        self.mobile_toggle.setText("Disable Mobile Access" if enabled else "Enable Mobile Access")
        self.mobile_port.setEnabled(not running)

    def _toggle_mobile_access(self) -> None:
        if self.mobile_config is None or self.mobile_server is None:
            return
        if self.mobile_config.enabled():
            self.mobile_config.set_enabled(False)
            self.mobile_server.stop()
        else:
            self.mobile_config.set_enabled(True)
            self.mobile_server.start()
        self.refresh_mobile_access()

    def _pair_device(self) -> None:
        if self.mobile_config is None or self.mobile_server is None:
            return
        if not self.mobile_config.enabled():
            self.mobile_config.set_enabled(True)
            self.mobile_server.start()
        code = self.mobile_config.generate_pairing_code()
        self.mobile_pairing.setText(code)
        QMessageBox.information(
            self,
            "DTIV Mobile Access",
            f"Pairing code: {code}\n\nEnter this code in the DTIV Mobile app while both devices are on the same network. "
            "The code is single-use and is invalidated after a successful pairing.",
        )
        self.refresh_mobile_access()


    def _revoke_selected_device(self) -> None:
        if self.mobile_config is None:
            return
        device_id = self.mobile_device_selector.currentData() if self.mobile_device_selector.count() else None
        if not device_id:
            QMessageBox.information(self, "DTIV Mobile Access", "There is no paired device selected.")
            return
        devices = {device.device_id: device for device in self.mobile_config.list_devices()}
        device = devices.get(str(device_id))
        label = device.name if device is not None else str(device_id)
        answer = QMessageBox.question(self, "Revoke device", f'Revoke Mobile Access for "{label}"?')
        if answer == QMessageBox.Yes:
            self.mobile_config.revoke_device(str(device_id))
            self.refresh_mobile_access()

    def _revoke_all_devices(self) -> None:
        if self.mobile_config is None:
            return
        devices = self.mobile_config.list_devices()
        if not devices:
            QMessageBox.information(self, "DTIV Mobile Access", "There are no paired devices.")
            return
        answer = QMessageBox.question(
            self,
            "Revoke devices",
            f"Revoke access for all {len(devices)} paired device(s)?",
        )
        if answer == QMessageBox.Yes:
            for device in devices:
                self.mobile_config.revoke_device(device.device_id)
            self.refresh_mobile_access()

    def _mobile_port_changed(self, value: int) -> None:
        if self.mobile_config is None or self.mobile_server is None or self.mobile_server.running:
            return
        self.mobile_config.set_port(int(value))
        self.refresh_mobile_access()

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
