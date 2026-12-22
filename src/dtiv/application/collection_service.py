from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from dtiv.application.media_view import MediaViewItem
from dtiv.infrastructure.database import Database
from dtiv.infrastructure.models import DtivCollection, Post, SavedItem, post_dtiv_collection, utcnow


class CollectionError(ValueError):
    pass


@dataclass(slots=True, frozen=True)
class CollectionRow:
    id: int
    name: str
    post_count: int


@dataclass(slots=True, frozen=True)
class CollectionPostRow:
    post_id: int
    username: str
    shortcode: str
    media_count: int
    archived: bool
    permalink: str
    preview_url: str | None
    media_type: str
    first_media_path: str | None
    media_items: tuple[MediaViewItem, ...]


class CollectionService:
    def __init__(self, db: Database):
        self.db = db

    @staticmethod
    def _clean_name(name: str) -> str:
        cleaned = " ".join(name.strip().split())
        if not cleaned:
            raise CollectionError("Collection name cannot be empty.")
        if len(cleaned) > 255:
            raise CollectionError("Collection name is too long.")
        return cleaned

    def list_collections(self) -> list[CollectionRow]:
        with self.db.session() as session:
            count_subquery = (
                select(
                    post_dtiv_collection.c.collection_id,
                    func.count(post_dtiv_collection.c.post_id).label("post_count"),
                )
                .group_by(post_dtiv_collection.c.collection_id)
                .subquery()
            )
            rows = session.execute(
                select(
                    DtivCollection.id,
                    DtivCollection.name,
                    func.coalesce(count_subquery.c.post_count, 0),
                )
                .outerjoin(count_subquery, count_subquery.c.collection_id == DtivCollection.id)
                .order_by(DtivCollection.name.collate("NOCASE"))
            ).all()
            return [CollectionRow(int(row[0]), row[1], int(row[2])) for row in rows]

    def create(self, name: str) -> CollectionRow:
        clean = self._clean_name(name)
        with self.db.session() as session:
            collection = DtivCollection(name=clean)
            session.add(collection)
            try:
                session.flush()
            except IntegrityError as exc:
                raise CollectionError(f'A Collection named "{clean}" already exists.') from exc
            return CollectionRow(collection.id, collection.name, 0)

    def rename(self, collection_id: int, name: str) -> None:
        clean = self._clean_name(name)
        with self.db.session() as session:
            collection = session.get(DtivCollection, collection_id)
            if collection is None:
                raise CollectionError("Collection was not found.")
            collection.name = clean
            collection.updated_at = utcnow()
            try:
                session.flush()
            except IntegrityError as exc:
                raise CollectionError(f'A Collection named "{clean}" already exists.') from exc

    def delete(self, collection_id: int) -> None:
        with self.db.session() as session:
            collection = session.get(DtivCollection, collection_id)
            if collection is None:
                return
            session.delete(collection)

    @staticmethod
    def _viewer_media(post: Post) -> tuple[MediaViewItem, ...]:
        local_media = sorted(post.media, key=lambda value: value.position)
        if local_media:
            return tuple(
                MediaViewItem(
                    position=value.position,
                    media_type=value.media_type,
                    local_path=value.local_path,
                )
                for value in local_media
            )
        remote_media = sorted(post.remote_media, key=lambda value: value.position)
        if remote_media:
            return tuple(
                MediaViewItem(
                    position=value.position,
                    media_type=value.media_type,
                    preview_url=value.preview_url,
                    media_url=value.media_url,
                )
                for value in remote_media
            )
        if post.saved_item is not None and post.saved_item.preview_url:
            return (
                MediaViewItem(
                    position=1,
                    media_type=(
                        "video" if post.saved_item.remote_media_type in {"video", "reel"} else "image"
                    ),
                    preview_url=post.saved_item.preview_url,
                ),
            )
        return ()

    def list_known_posts(self) -> list[CollectionPostRow]:
        """Return posts that are either Saved references or already archived.

        DTIV Collections organize known content, not only downloaded files.
        """
        with self.db.session() as session:
            posts = session.scalars(
                select(Post)
                .outerjoin(SavedItem, SavedItem.post_id == Post.id)
                .options(
                    selectinload(Post.media),
                    selectinload(Post.saved_item),
                    selectinload(Post.remote_media),
                )
                .where((Post.archived.is_(True)) | (SavedItem.status == "SAVED"))
                .order_by(Post.username.collate("NOCASE"), Post.shortcode)
            ).unique().all()
            result: list[CollectionPostRow] = []
            for post in posts:
                media_count = len(post.media)
                if not media_count and post.saved_item is not None:
                    media_count = post.saved_item.remote_media_count
                ordered_media = sorted(post.media, key=lambda value: value.position)
                if len(ordered_media) > 1:
                    media_type = "carousel"
                elif ordered_media:
                    media_type = ordered_media[0].media_type
                elif post.saved_item is not None:
                    media_type = post.saved_item.remote_media_type
                else:
                    media_type = "unknown"
                result.append(
                    CollectionPostRow(
                        post_id=post.id,
                        username=post.username,
                        shortcode=post.shortcode,
                        media_count=media_count,
                        archived=bool(post.archived),
                        permalink=post.permalink,
                        preview_url=post.saved_item.preview_url if post.saved_item is not None else None,
                        media_type=media_type,
                        first_media_path=ordered_media[0].local_path if ordered_media else None,
                        media_items=self._viewer_media(post),
                    )
                )
            return result


    def list_posts_for_collection(self, collection_id: int) -> list[CollectionPostRow]:
        """Return only posts explicitly assigned to the selected DTIV Collection."""
        with self.db.session() as session:
            posts = session.scalars(
                select(Post)
                .join(post_dtiv_collection, post_dtiv_collection.c.post_id == Post.id)
                .outerjoin(SavedItem, SavedItem.post_id == Post.id)
                .options(
                    selectinload(Post.media),
                    selectinload(Post.saved_item),
                    selectinload(Post.remote_media),
                )
                .where(post_dtiv_collection.c.collection_id == collection_id)
                .order_by(Post.username.collate("NOCASE"), Post.shortcode)
            ).unique().all()
            result: list[CollectionPostRow] = []
            for post in posts:
                media_count = len(post.media)
                if not media_count and post.saved_item is not None:
                    media_count = post.saved_item.remote_media_count
                ordered_media = sorted(post.media, key=lambda value: value.position)
                if len(ordered_media) > 1:
                    media_type = "carousel"
                elif ordered_media:
                    media_type = ordered_media[0].media_type
                elif post.saved_item is not None:
                    media_type = post.saved_item.remote_media_type
                else:
                    media_type = "unknown"
                result.append(
                    CollectionPostRow(
                        post_id=post.id,
                        username=post.username,
                        shortcode=post.shortcode,
                        media_count=media_count,
                        archived=bool(post.archived),
                        permalink=post.permalink,
                        preview_url=post.saved_item.preview_url if post.saved_item is not None else None,
                        media_type=media_type,
                        first_media_path=ordered_media[0].local_path if ordered_media else None,
                        media_items=self._viewer_media(post),
                    )
                )
            return result

    # Backward-compatible alias for older tests/integrations.
    def list_archived_posts(self) -> list[CollectionPostRow]:
        return [row for row in self.list_known_posts() if row.archived]

    def post_ids_for_collection(self, collection_id: int) -> set[int]:
        with self.db.session() as session:
            return set(
                session.scalars(
                    select(post_dtiv_collection.c.post_id).where(
                        post_dtiv_collection.c.collection_id == collection_id
                    )
                ).all()
            )

    def add_posts(self, collection_id: int, post_ids: list[int] | tuple[int, ...] | set[int]) -> None:
        ids = {int(value) for value in post_ids}
        if not ids:
            return
        with self.db.session() as session:
            collection = session.scalar(
                select(DtivCollection)
                .options(selectinload(DtivCollection.posts))
                .where(DtivCollection.id == collection_id)
            )
            if collection is None:
                raise CollectionError("Collection was not found.")
            existing = {post.id for post in collection.posts}
            posts = session.scalars(select(Post).where(Post.id.in_(ids - existing))).all()
            collection.posts.extend(posts)
            collection.updated_at = utcnow()

    def remove_posts(self, collection_id: int, post_ids: list[int] | tuple[int, ...] | set[int]) -> None:
        ids = {int(value) for value in post_ids}
        if not ids:
            return
        with self.db.session() as session:
            session.execute(
                delete(post_dtiv_collection).where(
                    post_dtiv_collection.c.collection_id == collection_id,
                    post_dtiv_collection.c.post_id.in_(ids),
                )
            )
            collection = session.get(DtivCollection, collection_id)
            if collection is not None:
                collection.updated_at = utcnow()
