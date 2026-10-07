from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


@dataclass(slots=True)
class NormalizedPost:
    source_url: str
    shortcode: str
    username: str
    caption: str | None = None
    display_name: str | None = None
    published_at: datetime | None = None
    extractor: str | None = None
    auth_source: str | None = None
    preview_url: str | None = None
    media_type: str = "image"
    media_count: int = 1
    raw_metadata: dict = field(default_factory=dict)

    @property
    def has_valid_identity(self) -> bool:
        username = (self.username or "").strip().lower()
        return username not in {"", "unknown", "unknown_user", "none", "null"}


@dataclass(slots=True)
class DownloadedMedia:
    source_path: Path
    media_type: str
    position: int
