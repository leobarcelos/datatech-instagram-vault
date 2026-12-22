from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class MediaViewItem:
    position: int
    media_type: str
    preview_url: str | None = None
    media_url: str | None = None
    local_path: str | None = None
