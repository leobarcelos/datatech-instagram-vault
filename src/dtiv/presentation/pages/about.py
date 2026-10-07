from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget
from PySide6.QtGui import QDesktopServices
from PySide6.QtCore import QUrl

from dtiv import __version__
from dtiv.presentation.icons import camera_icon


GITHUB_URL = "https://github.com/leobarcelos"


class AboutPage(QWidget):
    def __init__(self):
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 24, 28, 28)
        outer.setSpacing(14)

        title = QLabel("About")
        title.setObjectName("pageTitle")
        outer.addWidget(title)

        hero = QWidget()
        hero.setObjectName("aboutCard")
        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(22, 22, 22, 22)
        hero_layout.setSpacing(18)

        mark = QLabel()
        mark.setPixmap(camera_icon(72).pixmap(72, 72))
        mark.setAlignment(Qt.AlignTop | Qt.AlignHCenter)
        hero_layout.addWidget(mark)

        text_panel = QWidget()
        text_layout = QVBoxLayout(text_panel)
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(7)

        product = QLabel("DataTech Instagram Vault")
        product.setObjectName("aboutProduct")
        text_layout.addWidget(product)

        version = QLabel(f"DTIV {__version__}")
        version.setObjectName("mutedText")
        text_layout.addWidget(version)

        tagline = QLabel("Download. Organize. Preserve.")
        tagline.setObjectName("sectionTitle")
        text_layout.addWidget(tagline)

        description = QLabel(
            "Local-first Instagram discovery, organization and preservation tool built as part of the DataTech ecosystem."
        )
        description.setWordWrap(True)
        description.setObjectName("mutedText")
        text_layout.addWidget(description)
        hero_layout.addWidget(text_panel, 1)
        outer.addWidget(hero)

        credits_title = QLabel("Credits")
        credits_title.setObjectName("sectionTitle")
        outer.addWidget(credits_title)

        credits = QLabel(
            "<b>Idealization, concept, product direction and requirements:</b> Leo Barcelos<br>"
            "<b>Project:</b> DataTech Computing Solutions<br>"
            "<b>Development:</b> DataTech Computing Solutions with OpenAI ChatGPT"
        )
        credits.setWordWrap(True)
        credits.setTextFormat(Qt.RichText)
        outer.addWidget(credits)

        github_button = QPushButton("Open Leo's GitHub — @leobarcelos")
        github_button.setProperty("role", "primary")
        github_button.setToolTip(GITHUB_URL)
        github_button.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(GITHUB_URL)))
        outer.addWidget(github_button, 0, Qt.AlignLeft)

        note = QLabel(
            "DTIV is designed around local ownership of the archive: downloaded media, metadata and provenance remain under the user's control."
        )
        note.setWordWrap(True)
        note.setObjectName("mutedText")
        outer.addWidget(note)
        outer.addStretch(1)
