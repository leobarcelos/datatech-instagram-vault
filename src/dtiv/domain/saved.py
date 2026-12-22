from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(slots=True, frozen=True)
class RemoteInstagramCollection:
    external_id: str
    name: str
    media_count: int | None = None


@dataclass(slots=True, frozen=True)
class RemoteSavedMedia:
    position: int
    media_type: str
    preview_url: str | None
    media_url: str | None


@dataclass(slots=True, frozen=True)
class RemoteSavedPost:
    shortcode: str
    username: str
    permalink: str
    caption: str | None
    preview_url: str | None
    media_type: str
    media_count: int
    collection_ids: tuple[str, ...] = field(default_factory=tuple)
    media_items: tuple[RemoteSavedMedia, ...] = field(default_factory=tuple)
    published_at: datetime | None = None


@dataclass(slots=True, frozen=True)
class SavedSyncPayload:
    collections: tuple[RemoteInstagramCollection, ...]
    posts: tuple[RemoteSavedPost, ...]
    complete: bool
    pages_fetched: int
    next_cursor: str | None = None
