from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.orm import selectinload

from dtiv.application.media_view import MediaViewItem
from dtiv.infrastructure.database import Database
from dtiv.infrastructure.models import LibraryItem, MediaItem, Post




@dataclass(slots=True)
class LibraryCleanupResult:
    removed_items: int
    post_ids: tuple[int, ...]


@dataclass(slots=True)
class LibraryRow:
    post_id: int
    username: str
    shortcode: str
    permalink: str
    caption: str | None
    path: str
    sidecar_path: str
    archived_at: str
    media_count: int
    media_types: tuple[str, ...]
    media_paths: tuple[str, ...]
    dtiv_collection_ids: tuple[int, ...]
    dtiv_collection_names: tuple[str, ...]

    @property
    def media_items(self) -> tuple[MediaViewItem, ...]:
        return tuple(
            MediaViewItem(
                position=index,
                media_type=media_type,
                local_path=media_path,
            )
            for index, (media_type, media_path) in enumerate(
                zip(self.media_types, self.media_paths), start=1
            )
        )

    @property
    def media_summary(self) -> str:
        unique = []
        for value in self.media_types:
            if value not in unique:
                unique.append(value)
        labels = {"image": "Image", "video": "Video"}
        return "+".join(labels.get(item, item.title()) for item in unique) or "Unknown"

    @property
    def first_media_path(self) -> str | None:
        return self.media_paths[0] if self.media_paths else None

    @property
    def preview_media_path(self) -> str | None:
        for media_type, media_path in zip(self.media_types, self.media_paths):
            if media_type == "image":
                return media_path
        return self.first_media_path

    @property
    def folder(self) -> Path:
        return Path(self.path)


class LibraryService:
    def __init__(self, db: Database):
        self.db = db

    def cleanup_missing_items(self) -> LibraryCleanupResult:
        """Remove stale Library records whose archived media no longer exists.

        This intentionally changes only DTIV's database state. It never deletes
        files from disk. If every recorded media file for a Library item has
        been moved or removed externally, the LibraryItem and MediaItem rows are
        cleared and the Post is marked as not archived again. Saved references
        and Collection membership are preserved so the post can be downloaded
        again later.

        Partially missing carousels are left untouched in this hotfix: at least
        one recorded media file must still exist for the Library entry to remain.
        """
        removed_post_ids: list[int] = []
        with self.db.session() as session:
            rows = session.execute(
                select(Post, LibraryItem)
                .join(LibraryItem, LibraryItem.post_id == Post.id)
                .options(selectinload(Post.media), selectinload(Post.dtiv_collections))
                .order_by(LibraryItem.archived_at.desc())
            ).all()

            seen: set[int] = set()
            for post, _item in rows:
                if post.id in seen:
                    continue
                seen.add(post.id)

                media_paths = [Path(media.local_path) for media in post.media if media.local_path]
                has_existing_media = any(path.is_file() for path in media_paths)
                if has_existing_media:
                    continue

                session.execute(delete(LibraryItem).where(LibraryItem.post_id == post.id))
                session.execute(delete(MediaItem).where(MediaItem.post_id == post.id))
                post.archived = False
                removed_post_ids.append(post.id)

        return LibraryCleanupResult(
            removed_items=len(removed_post_ids),
            post_ids=tuple(removed_post_ids),
        )

    def list_items(self) -> list[LibraryRow]:
        with self.db.session() as session:
            rows = session.execute(
                select(Post, LibraryItem)
                .join(LibraryItem, LibraryItem.post_id == Post.id)
                .options(selectinload(Post.media), selectinload(Post.dtiv_collections))
                .order_by(LibraryItem.archived_at.desc())
            ).all()
            result: list[LibraryRow] = []
            for post, item in rows:
                media = sorted(post.media, key=lambda value: value.position)
                result.append(
                    LibraryRow(
                        post_id=post.id,
                        username=post.username,
                        shortcode=post.shortcode,
                        permalink=post.permalink,
                        caption=post.caption,
                        path=item.library_path,
                        sidecar_path=item.sidecar_path,
                        archived_at=item.archived_at.isoformat(timespec="seconds"),
                        media_count=len(media),
                        media_types=tuple(value.media_type for value in media),
                        media_paths=tuple(value.local_path for value in media),
                        dtiv_collection_ids=tuple(value.id for value in post.dtiv_collections),
                        dtiv_collection_names=tuple(value.name for value in post.dtiv_collections),
                    )
                )
            return result
