from __future__ import annotations

import sys

from PySide6.QtCore import QProcess, Signal
from PySide6.QtWidgets import QLabel, QMessageBox, QPushButton, QVBoxLayout, QWidget


class ExploreLauncherPage(QWidget):
    """Lightweight launcher for the isolated DTIV Explore process.

    Qt WebEngine is deliberately not imported by the main DTIV process. The
    Chromium-backed browser lives only in ``dtiv.explore_main`` and disappears
    with that process when the Explore window is closed.
    """

    process_started = Signal()
    process_finished = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._process = QProcess(self)
        self._process.finished.connect(self._finished)
        self._process.errorOccurred.connect(self._process_error)

        layout = QVBoxLayout(self)
        title = QLabel("Explore")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        note = QLabel(
            "Explore now runs in a separate DTIV process. This keeps Chromium / Qt WebEngine "
            "out of the main application and releases its memory when the Explore window closes."
        )
        note.setObjectName("mutedText")
        note.setWordWrap(True)
        layout.addWidget(note)

        self.status = QLabel("Explore is not running.")
        self.status.setObjectName("summaryText")
        layout.addWidget(self.status)

        self.launch_button = QPushButton("Open DTIV Explore")
        self.launch_button.setProperty("role", "primary")
        self.launch_button.clicked.connect(self.launch)
        layout.addWidget(self.launch_button)
        layout.addStretch(1)

    def is_running(self) -> bool:
        return self._process.state() != QProcess.NotRunning

    def launch(self):
        if self.is_running():
            self.status.setText("DTIV Explore is already running in its own process.")
            return
        self.status.setText("Starting DTIV Explore…")
        self.launch_button.setEnabled(False)
        self._process.setProgram(sys.executable)
        self._process.setArguments(["-m", "dtiv.explore_main"])
        self._process.start()
        if not self._process.waitForStarted(3000):
            self.launch_button.setEnabled(True)
            self.status.setText("Could not start DTIV Explore.")
            return
        self.status.setText("DTIV Explore is running in a separate process.")
        self.process_started.emit()

    def _finished(self, _exit_code: int, _exit_status):
        self.launch_button.setEnabled(True)
        self.status.setText("Explore closed. Chromium memory has been released.")
        self.process_finished.emit()

    def _process_error(self, _error):
        self.launch_button.setEnabled(True)
        if not self.is_running():
            self.status.setText("Could not start DTIV Explore.")
            QMessageBox.warning(
                self,
                "DTIV Explore",
                "The isolated Explore process could not be started. Check the Python environment and try again.",
            )
