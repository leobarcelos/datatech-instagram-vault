from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)


class _VersionCard(QFrame):
    def __init__(self, version: str, title: str, bullets: list[str], badge: str | None = None):
        super().__init__()
        self.setObjectName("versionCard")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(7)

        heading = QLabel(f"{version}  ·  {title}" if title else version)
        heading.setObjectName("versionHeading")
        layout.addWidget(heading)

        if badge:
            badge_label = QLabel(badge)
            badge_label.setObjectName("versionBadge")
            badge_label.setMaximumWidth(150)
            layout.addWidget(badge_label)

        for bullet in bullets:
            label = QLabel(f"• {bullet}")
            label.setObjectName("versionBullet")
            label.setWordWrap(True)
            label.setTextInteractionFlags(Qt.TextSelectableByMouse)
            layout.addWidget(label)


class DashboardPage(QWidget):
    """Release-oriented home for DTIV Desktop.

    The dashboard intentionally keeps the visible history concise. The repository
    CHANGELOG remains the complete engineering log; this surface is the in-app
    summary of what users gained in each public desktop release.
    """

    def __init__(self):
        super().__init__()

        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 24, 28, 24)
        outer.setSpacing(10)

        title = QLabel("Dashboard")
        title.setObjectName("pageTitle")
        outer.addWidget(title)

        intro = QLabel(
            "Version history and release highlights for DataTech Instagram Vault Desktop."
        )
        intro.setObjectName("mutedText")
        intro.setWordWrap(True)
        outer.addWidget(intro)

        scroll = QScrollArea()
        scroll.setObjectName("dashboardScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        content = QWidget()
        content.setObjectName("dashboardContent")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 10, 8, 18)
        layout.setSpacing(12)

        whats_new = QLabel("What’s New")
        whats_new.setObjectName("sectionTitle")
        layout.addWidget(whats_new)

        layout.addWidget(
            _VersionCard(
                "v0.2.0-test.4",
                "Collection Filtering, Device Control & Release Readiness",
                [
                    "Adds Bonjour/mDNS discovery for Mobile Access without making API availability depend on discovery.",
                    "Adds fullscreen Media Viewer controls plus Home/End carousel navigation shortcuts.",
                    "Persists Queue pause state and adds Retry All Failed for bulk recovery.",
                    "Hardens Windows updates by stopping only installed DTIV Python processes and clearing stale app files.",
                    "Adds Saved and Library sorting by newest, oldest or username.",
                    "No database migration is required.",
                ],
                badge="TEST BUILD",
            )
        )

        layout.addWidget(
            _VersionCard(
                "v0.2.0-test.2",
                "Windows Integration & Workflow Polish",
                [
                    "Added conventional per-user installation, shortcuts and safe uninstall.",
                    "Added Queue Pause/Resume, Collections filters and exportable Diagnostics.",
                ],
            )
        )

        layout.addWidget(
            _VersionCard(
                "v0.2.0-test.1",
                "Storage, Search & Diagnostics",
                [
                    "Introduced Storage / Cache Manager and protected Reference Previews.",
                    "Added logical Storage Volumes and Saved/Library search filters.",
                    "Added Queue status filtering and runtime Diagnostics.",
                ],
            )
        )

        layout.addWidget(
            _VersionCard(
                "v0.2.0-dev.1",
                "Mobile Access foundation",
                [
                    "Introduced the optional authenticated local API for Saved, Collections, Library and Queue.",
                    "Added pairing codes, per-device tokens and remote Queue/Collection actions.",
                ],
            )
        )

        layout.addWidget(
            _VersionCard(
                "v0.1.1",
                "Saved Lightbox Preview",
                [
                    "Double-click a Saved card to inspect its cached preview at a larger size.",
                    "Navigate the visible Saved page with Previous/Next or the Left/Right arrow keys.",
                    "Press Esc to close the preview and use Open Original to jump to Instagram.",
                    "Opening the lightbox never downloads or archives the original media automatically.",
                    "Includes the Saved collection fade and Library stale-entry cleanup from the v0.1.0 hotfixes.",
                    "DTIV Mobile Companion for iPhone/iPad remains roadmap-only and is not part of this desktop release.",
                ],
                badge="STABLE BASE",
            )
        )

        history = QLabel("Version History")
        history.setObjectName("sectionTitle")
        layout.addWidget(history)

        layout.addWidget(
            _VersionCard(
                "v0.1.0 Patch 2",
                "Library cleanup",
                [
                    "Library reconciles its database with files that still exist on disk.",
                    "Refresh / Clean Missing removes stale Library records after media is moved or deleted externally.",
                    "Saved references and DTIV Collection membership are preserved so the post can be downloaded again.",
                ],
            )
        )

        layout.addWidget(
            _VersionCard(
                "v0.1.0 Patch 1",
                "Collection fade",
                [
                    "Saved posts already assigned to a DTIV Collection appear visually faded.",
                    "Faded items remain selectable and keep the neon-red selection border when selected.",
                    "Saved refreshes immediately after Add to Collection.",
                ],
            )
        )

        layout.addWidget(
            _VersionCard(
                "v0.1.0",
                "First stable release",
                [
                    "Authenticated downloads for Instagram images, videos, Reels and carousels.",
                    "Persistent Saved index with incremental batches of 200 and Instagram Collection reconstruction.",
                    "Save Reference / DTIV Saved with later download through the persistent Queue.",
                    "Visual DTIV Collections with multi-selection and direct Queue actions.",
                    "Library with image/video thumbnails, FFmpeg support, metadata, provenance and SHA-256 tracking.",
                    "Configurable default and ad-hoc download destinations without losing DTIV tracking.",
                    "Light-gray / black / neon-red design system, About page and GitHub credits.",
                ],
            )
        )

        footer = QLabel(
            "For the full engineering-level history, see CHANGELOG.md in the DTIV repository."
        )
        footer.setObjectName("mutedText")
        footer.setWordWrap(True)
        layout.addWidget(footer)
        layout.addStretch(1)

        scroll.setWidget(content)
        outer.addWidget(scroll, 1)
