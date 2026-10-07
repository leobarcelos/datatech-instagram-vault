from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import delete, select
from sqlalchemy.orm import selectinload

from dtiv.domain.media import NormalizedPost
from dtiv.domain.saved import SavedSyncPayload
from dtiv.infrastructure.database import Database
from dtiv.infrastructure.models import (
    InstagramCollection,
    Post,
    SavedItem,
    SavedSource,
    SavedSyncState,
    post_instagram_collection,
    utcnow,
)


@dataclass(slots=True, frozen=True)
class SavedCollectionRow:
    id: int
    external_id: str
    name: str
    post_count: int


@dataclass(slots=True, frozen=True)
class SavedRow:
    post_id: int
    username: str
    shortcode: str
    permalink: str
    caption: str | None
    preview_url: str | None
    media_type: str
    media_count: int
    archived: bool
    status: str
    collection_ids: tuple[int, ...]
    from_instagram: bool
    from_dtiv: bool
    in_dtiv_collection: bool

    @property
    def source_label(self) -> str:
        if self.from_instagram and self.from_dtiv:
            return "Instagram + DTIV"
        if self.from_dtiv:
            return "DTIV"
        return "Instagram"


@dataclass(slots=True, frozen=True)
class SavedSyncResult:
    posts_seen: int
    collections_seen: int
    new_posts: int
    updated_posts: int
    complete: bool
    pages_fetched: int
    next_cursor: str | None = None


@dataclass(slots=True, frozen=True)
class SavedSyncStateRow:
    next_cursor: str | None
    reached_end: bool


class SavedService:
    def __init__(self, db: Database):
        self.db = db

    def save_reference(self, post_info: NormalizedPost) -> SavedRow:
        """Save metadata/thumbnail reference locally without downloading originals."""
        if not post_info.has_valid_identity:
            raise ValueError("A referência precisa ter um username válido.")

        now = utcnow()
        with self.db.session() as session:
            post = session.scalar(select(Post).where(Post.shortcode == post_info.shortcode))
            if post is None:
                post = Post(
                    shortcode=post_info.shortcode,
                    permalink=post_info.source_url,
                    username=post_info.username,
                    display_name=post_info.display_name,
                    caption=post_info.caption,
                    published_at=post_info.published_at,
                    first_seen_at=now,
                    last_seen_at=now,
                    archived=False,
                )
                session.add(post)
                session.flush()
            else:
                post.permalink = post_info.source_url or post.permalink
                post.username = post_info.username or post.username
                post.display_name = post_info.display_name or post.display_name
                if post_info.caption is not None:
                    post.caption = post_info.caption
                if post_info.published_at is not None:
                    post.published_at = post_info.published_at
                post.last_seen_at = now

            saved = session.scalar(select(SavedItem).where(SavedItem.post_id == post.id))
            saved_preexisting = saved is not None
            if saved is None:
                saved = SavedItem(
                    post_id=post.id,
                    preview_url=post_info.preview_url,
                    remote_media_type=post_info.media_type or "image",
                    remote_media_count=max(1, int(post_info.media_count or 1)),
                    status="SAVED",
                    first_seen_at=now,
                    last_seen_at=now,
                )
                session.add(saved)
            else:
                saved.preview_url = post_info.preview_url or saved.preview_url
                saved.remote_media_type = post_info.media_type or saved.remote_media_type
                saved.remote_media_count = max(1, int(post_info.media_count or saved.remote_media_count or 1))
                saved.status = "SAVED"
                saved.last_seen_at = now

            source = self._get_or_create_source(session, post.id, assume_instagram=saved_preexisting)
            source.from_dtiv = True
            source.updated_at = now
            session.flush()
            post_id = post.id

        return self.get_saved(post_id)

    def get_saved(self, post_id: int) -> SavedRow:
        with self.db.session() as session:
            post = session.scalar(
                select(Post)
                .options(
                    selectinload(Post.instagram_collections),
                    selectinload(Post.dtiv_collections),
                    selectinload(Post.saved_item),
                )
                .where(Post.id == post_id)
            )
            if post is None or post.saved_item is None:
                raise ValueError(f"Saved post #{post_id} não existe.")
            source = session.scalar(select(SavedSource).where(SavedSource.post_id == post.id))
            return self._to_saved_row(post, source)

    def apply_sync(
        self,
        payload: SavedSyncPayload,
        *,
        mark_missing: bool | None = None,
        update_cursor: bool = False,
    ) -> SavedSyncResult:
        new_posts = 0
        updated_posts = 0
        now = utcnow()
        if mark_missing is None:
            mark_missing = payload.complete

        with self.db.session() as session:
            collection_map: dict[str, InstagramCollection] = {}
            for remote in payload.collections:
                collection = session.scalar(
                    select(InstagramCollection).where(InstagramCollection.external_id == remote.external_id)
                )
                if collection is None:
                    collection = InstagramCollection(
                        external_id=remote.external_id,
                        name=remote.name,
                        first_seen_at=now,
                        last_seen_at=now,
                    )
                    session.add(collection)
                    session.flush()
                else:
                    # Do not let a placeholder overwrite a real collection name.
                    if not remote.name.startswith("Collection ") or collection.name.startswith("Collection "):
                        collection.name = remote.name
                    collection.last_seen_at = now
                collection_map[remote.external_id] = collection

            seen_post_ids: set[int] = set()
            for remote in payload.posts:
                post = session.scalar(select(Post).where(Post.shortcode == remote.shortcode))
                if post is None:
                    post = Post(
                        shortcode=remote.shortcode,
                        permalink=remote.permalink,
                        username=remote.username,
                        caption=remote.caption,
                        published_at=remote.published_at,
                        first_seen_at=now,
                        last_seen_at=now,
                        archived=False,
                    )
                    session.add(post)
                    session.flush()
                    new_posts += 1
                else:
                    post.permalink = remote.permalink
                    post.username = remote.username
                    if remote.caption:
                        post.caption = remote.caption
                    if remote.published_at:
                        post.published_at = remote.published_at
                    post.last_seen_at = now
                    updated_posts += 1

                saved = session.scalar(select(SavedItem).where(SavedItem.post_id == post.id))
                if saved is None:
                    saved = SavedItem(
                        post_id=post.id,
                        preview_url=remote.preview_url,
                        remote_media_type=remote.media_type,
                        remote_media_count=remote.media_count,
                        status="SAVED",
                        first_seen_at=now,
                        last_seen_at=now,
                    )
                    session.add(saved)
                else:
                    saved.preview_url = remote.preview_url or saved.preview_url
                    saved.remote_media_type = remote.media_type
                    saved.remote_media_count = remote.media_count
                    saved.status = "SAVED"
                    saved.last_seen_at = now

                source = self._get_or_create_source(session, post.id)
                source.from_instagram = True
                source.updated_at = now

                seen_post_ids.add(post.id)
                session.execute(
                    delete(post_instagram_collection).where(post_instagram_collection.c.post_id == post.id)
                )
                for external_id in remote.collection_ids:
                    collection = collection_map.get(external_id)
                    if collection is not None:
                        session.execute(
                            post_instagram_collection.insert().values(
                                post_id=post.id,
                                collection_id=collection.id,
                            )
                        )

            # Only an explicitly authoritative full sweep may mark Instagram
            # references missing. Local DTIV references are never removed by it.
            if mark_missing:
                previous = session.scalars(select(SavedItem)).all()
                for saved in previous:
                    if saved.post_id in seen_post_ids:
                        continue
                    source = self._get_or_create_source(session, saved.post_id, assume_instagram=True)
                    if source.from_instagram:
                        source.from_instagram = False
                        source.updated_at = now
                        if not source.from_dtiv:
                            saved.status = "REMOVED"

            if update_cursor:
                state = session.get(SavedSyncState, 1)
                if state is None:
                    state = SavedSyncState(id=1)
                    session.add(state)
                state.next_cursor = payload.next_cursor
                state.reached_end = payload.complete or payload.next_cursor is None
                state.updated_at = now

        return SavedSyncResult(
            posts_seen=len(payload.posts),
            collections_seen=len(payload.collections),
            new_posts=new_posts,
            updated_posts=updated_posts,
            complete=payload.complete,
            pages_fetched=payload.pages_fetched,
            next_cursor=payload.next_cursor,
        )

    def reset_sync_state(self) -> None:
        with self.db.session() as session:
            state = session.get(SavedSyncState, 1)
            if state is None:
                state = SavedSyncState(id=1)
                session.add(state)
            state.next_cursor = None
            state.reached_end = False
            state.updated_at = utcnow()

    def sync_state(self) -> SavedSyncStateRow:
        with self.db.session() as session:
            state = session.get(SavedSyncState, 1)
            if state is None:
                return SavedSyncStateRow(None, False)
            return SavedSyncStateRow(state.next_cursor, bool(state.reached_end))

    def list_collections(self) -> list[SavedCollectionRow]:
        with self.db.session() as session:
            rows = session.scalars(
                select(InstagramCollection)
                .options(selectinload(InstagramCollection.posts).selectinload(Post.saved_item))
                .order_by(InstagramCollection.name.collate("NOCASE"))
            ).all()
            return [
                SavedCollectionRow(
                    id=row.id,
                    external_id=row.external_id or "",
                    name=row.name,
                    post_count=sum(1 for post in row.posts if post.saved_item and post.saved_item.status == "SAVED"),
                )
                for row in rows
            ]

    def list_saved(
        self,
        *,
        collection_id: int | None = None,
        archive_filter: str = "all",
    ) -> list[SavedRow]:
        with self.db.session() as session:
            stmt = (
                select(Post)
                .join(SavedItem, SavedItem.post_id == Post.id)
                .options(
                    selectinload(Post.instagram_collections),
                    selectinload(Post.dtiv_collections),
                    selectinload(Post.saved_item),
                )
                .where(SavedItem.status == "SAVED")
                .order_by(SavedItem.last_seen_at.desc())
            )
            if collection_id is not None:
                stmt = stmt.join(post_instagram_collection).where(
                    post_instagram_collection.c.collection_id == collection_id
                )
            if archive_filter == "archived":
                stmt = stmt.where(Post.archived.is_(True))
            elif archive_filter == "pending":
                stmt = stmt.where(Post.archived.is_(False))

            posts = session.scalars(stmt).unique().all()
            source_map = {
                row.post_id: row for row in session.scalars(select(SavedSource)).all()
            }
            result: list[SavedRow] = []
            for post in posts:
                saved = post.saved_item
                if saved is None:
                    continue
                source = source_map.get(post.id)
                result.append(self._to_saved_row(post, source))
            return result

    def counts(self) -> tuple[int, int]:
        rows = self.list_saved()
        return len(rows), sum(1 for row in rows if row.archived)

    @staticmethod
    def _get_or_create_source(session, post_id: int, *, assume_instagram: bool = False) -> SavedSource:
        source = session.scalar(select(SavedSource).where(SavedSource.post_id == post_id))
        if source is None:
            source = SavedSource(
                post_id=post_id,
                from_instagram=assume_instagram,
                from_dtiv=False,
                updated_at=utcnow(),
            )
            session.add(source)
            session.flush()
        return source

    @staticmethod
    def _to_saved_row(post: Post, source: SavedSource | None) -> SavedRow:
        saved = post.saved_item
        if saved is None:
            raise ValueError("Post is not saved")
        # Rows created by dev.9/dev.10 predate saved_sources. Treat them as
        # Instagram-originated until a source record is materialized.
        from_instagram = True if source is None else bool(source.from_instagram)
        from_dtiv = False if source is None else bool(source.from_dtiv)
        return SavedRow(
            post_id=post.id,
            username=post.username,
            shortcode=post.shortcode,
            permalink=post.permalink,
            caption=post.caption,
            preview_url=saved.preview_url,
            media_type=saved.remote_media_type,
            media_count=saved.remote_media_count,
            archived=post.archived,
            status=saved.status,
            collection_ids=tuple(value.id for value in post.instagram_collections),
            from_instagram=from_instagram,
            from_dtiv=from_dtiv,
            in_dtiv_collection=bool(post.dtiv_collections),
        )
