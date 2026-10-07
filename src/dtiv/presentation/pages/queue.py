from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from dtiv.application.queue_controller import QueueController
from dtiv.application.queue_service import QueueRow, QueueService


class QueuePage(QWidget):
    def __init__(self, service: QueueService, controller: QueueController):
        super().__init__()
        self.service = service
        self.controller = controller
        self.rows: list[QueueRow] = []

        layout = QVBoxLayout(self)
        title = QLabel("Queue")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        self.summary = QLabel("0 jobs")
        self.summary.setObjectName("summaryText")
        layout.addWidget(self.summary)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(["ID", "Status", "Attempts", "Created", "Destination", "URL", "Error"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.itemSelectionChanged.connect(self._selection_changed)
        layout.addWidget(self.table, 1)

        actions = QHBoxLayout()
        self.retry_button = QPushButton("Retry")
        self.retry_button.setProperty("role", "accentOutline")
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.setProperty("role", "danger")
        self.refresh_button = QPushButton("Refresh")
        actions.addWidget(self.retry_button)
        actions.addWidget(self.cancel_button)
        actions.addWidget(self.refresh_button)
        actions.addStretch(1)
        layout.addLayout(actions)

        note = QLabel(
            "A fila roda automaticamente, um job por vez nesta build. "
            "Cancelamento durante um download é lógico e pode aguardar o comando atual do extractor terminar."
        )
        note.setWordWrap(True)
        note.setObjectName("mutedText")
        layout.addWidget(note)

        self.retry_button.clicked.connect(self._retry)
        self.cancel_button.clicked.connect(self._cancel)
        self.refresh_button.clicked.connect(self.refresh)
        self.controller.changed.connect(self.refresh)
        self._set_action_state(None)
        self.refresh()

    def refresh(self):
        selected_id = self._selected_row().id if self._selected_row() else None
        self.rows = self.service.list_jobs()
        self.table.setRowCount(len(self.rows))

        counts: dict[str, int] = {}
        selected_index = None
        for row_index, row in enumerate(self.rows):
            counts[row.status] = counts.get(row.status, 0) + 1
            values = [
                str(row.id),
                row.status,
                str(row.attempt_count),
                row.created_at.replace("T", " "),
                row.destination_root or "DTIV Library",
                row.source_url,
                row.error_message or "",
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column in {0, 2}:
                    item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(row_index, column, item)
            if selected_id == row.id:
                selected_index = row_index

        active = sum(counts.get(status, 0) for status in ("QUEUED", "RESOLVING", "DOWNLOADING", "POSTPROCESSING", "INDEXING"))
        self.summary.setText(
            f"{len(self.rows)} job(s) · {active} active/pending · "
            f"{counts.get('COMPLETED', 0)} completed · {counts.get('FAILED', 0)} failed"
        )

        self.table.resizeColumnToContents(0)
        self.table.resizeColumnToContents(1)
        self.table.resizeColumnToContents(2)
        self.table.resizeColumnToContents(3)

        if selected_index is not None:
            self.table.selectRow(selected_index)
        elif self.rows:
            self.table.selectRow(0)
        else:
            self._set_action_state(None)

    def _selected_row(self) -> QueueRow | None:
        selected = self.table.selectionModel().selectedRows() if hasattr(self, "table") else []
        if not selected:
            return None
        index = selected[0].row()
        if 0 <= index < len(self.rows):
            return self.rows[index]
        return None

    def _selection_changed(self):
        self._set_action_state(self._selected_row())

    def _set_action_state(self, row: QueueRow | None):
        if row is None:
            self.retry_button.setEnabled(False)
            self.cancel_button.setEnabled(False)
            return
        self.retry_button.setEnabled(row.status in {"FAILED", "CANCELLED"})
        self.cancel_button.setEnabled(row.status not in {"COMPLETED", "CANCELLED"})

    def _retry(self):
        row = self._selected_row()
        if row is None:
            return
        if not self.controller.retry(row.id):
            QMessageBox.information(self, "DTIV", "Este job não pode ser reenfileirado no estado atual.")
        self.refresh()

    def _cancel(self):
        row = self._selected_row()
        if row is None:
            return
        if not self.controller.cancel(row.id):
            QMessageBox.information(self, "DTIV", "Este job não pode ser cancelado no estado atual.")
        self.refresh()
