from __future__ import annotations

import json
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select

from dtiv.application.extractor_chain import ExtractorChain
from dtiv.application.filename import canonical_filename, sanitize_component
from dtiv.application.hashing import sha256_file
from dtiv.domain.media import NormalizedPost
from dtiv.infrastructure.database import Database
from dtiv.infrastructure.models import LibraryItem, MediaItem, Post
from dtiv.infrastructure.paths import AppPaths


class ArchiveService:
    def __init__(self, db: Database, paths: AppPaths, extractors: ExtractorChain):
        self.db = db
        self.paths = paths
        self.extractors = extractors

    def inspect(self, url: str) -> NormalizedPost:
        _, post = self.extractors.inspect(url)
        return post

    def archive_url(self, url: str, progress=None, destination_root: Path | str | None = None) -> Post:
        if progress is not None:
            progress("RESOLVING")
        preferred, post_info = self.extractors.inspect(url)

        # v0.1 default: do not redownload an already archived post implicitly.
        # Exception: dev builds before .5 could archive content as @unknown_user
        # when Instagram metadata was incomplete. Those entries are reprocessed
        # once a valid identity can be obtained.
        old_library_path: Path | None = None
        with self.db.session() as session:
            existing = session.scalar(select(Post).where(Post.shortcode == post_info.shortcode))
            if existing is not None and existing.archived and existing.media:
                existing_username = (existing.username or "").strip().lower()
                if existing_username not in {"", "unknown", "unknown_user", "none", "null"}:
                    existing.permalink = url
                    existing.display_name = post_info.display_name or existing.display_name
                    if post_info.caption is not None:
                        existing.caption = post_info.caption
                    existing.last_seen_at = datetime.now(timezone.utc)
                    if progress is not None:
                        progress("INDEXING")
                    session.flush()
                    session.refresh(existing)
                    return existing

                legacy_library = session.scalar(
                    select(LibraryItem).where(LibraryItem.post_id == existing.id)
                )
                if legacy_library is not None:
                    old_library_path = Path(legacy_library.library_path)

        archive_root = Path(destination_root).expanduser().resolve() if destination_root else self.paths.library
        archive_root.mkdir(parents=True, exist_ok=True)

        stage = self.paths.staging / uuid.uuid4().hex
        stage.mkdir(parents=True, exist_ok=True)
        moved_targets: list[Path] = []
        sidecar: Path | None = None
        sidecar_existed = False
        committed = False
        target_dir: Path | None = None
        try:
            if progress is not None:
                progress("DOWNLOADING")
            extractor_name, downloaded = self.extractors.download(url, stage, preferred)
            if progress is not None:
                progress("POSTPROCESSING")
            target_dir = (
                archive_root
                / sanitize_component(post_info.username, "unknown_user")
                / sanitize_component(post_info.shortcode, "unknown_post")
            )
            target_dir.mkdir(parents=True, exist_ok=True)

            archived_files: list[dict] = []
            for media in downloaded:
                filename = canonical_filename(
                    post_info.username,
                    post_info.shortcode,
                    media.position,
                    media.source_path,
                    total=len(downloaded),
                )
                target = self._unique_target(target_dir / filename)
                shutil.move(str(media.source_path), target)
                moved_targets.append(target)
                digest = sha256_file(target)
                archived_files.append(
                    {
                        "position": media.position,
                        "media_type": media.media_type,
                        "filename": target.name,
                        "path": str(target),
                        "sha256": digest,
                        "bytes_size": target.stat().st_size,
                    }
                )

            sidecar = target_dir / "metadata.json"
            sidecar_existed = sidecar.exists()
            sidecar_payload = {
                "schema": "dtiv-sidecar-v1",
                "platform": "instagram",
                "source_url": url,
                "shortcode": post_info.shortcode,
                "username": post_info.username,
                "display_name": post_info.display_name,
                "caption": post_info.caption,
                "extractor": extractor_name,
                "archived_at": datetime.now(timezone.utc).isoformat(),
                "storage_root": str(archive_root),
                "media": archived_files,
            }
            sidecar.write_text(json.dumps(sidecar_payload, ensure_ascii=False, indent=2), encoding="utf-8")

            if progress is not None:
                progress("INDEXING")
            with self.db.session() as session:
                post = session.scalar(select(Post).where(Post.shortcode == post_info.shortcode))
                if post is None:
                    post = Post(
                        shortcode=post_info.shortcode,
                        permalink=url,
                        username=post_info.username,
                        display_name=post_info.display_name,
                        caption=post_info.caption,
                        archived=True,
                    )
                    session.add(post)
                    session.flush()
                else:
                    post.permalink = url
                    post.username = post_info.username
                    post.display_name = post_info.display_name
                    post.caption = post_info.caption
                    post.archived = True
                    post.last_seen_at = datetime.now(timezone.utc)
                    for existing in list(post.media):
                        session.delete(existing)
                    # Flush deletions before inserting replacement media with the
                    # same (post_id, position) unique key.
                    session.flush()

                for item in archived_files:
                    session.add(
                        MediaItem(
                            post_id=post.id,
                            position=item["position"],
                            media_type=item["media_type"],
                            filename=item["filename"],
                            local_path=item["path"],
                            sha256=item["sha256"],
                            bytes_size=item["bytes_size"],
                        )
                    )

                existing_library = session.scalar(select(LibraryItem).where(LibraryItem.post_id == post.id))
                if existing_library is None:
                    session.add(
                        LibraryItem(
                            post_id=post.id,
                            library_path=str(target_dir),
                            sidecar_path=str(sidecar),
                        )
                    )
                else:
                    existing_library.library_path = str(target_dir)
                    existing_library.sidecar_path = str(sidecar)
                session.flush()
                session.refresh(post)
                result = post
            committed = True

            # Clean up a legacy @unknown_user directory only after the corrected
            # archive and database transaction succeeded. Never remove anything
            # outside DTIV's own Library root.
            if old_library_path is not None and old_library_path != target_dir:
                try:
                    resolved_old = old_library_path.resolve()
                    resolved_root = self.paths.library.resolve()
                    if resolved_old.is_relative_to(resolved_root):
                        shutil.rmtree(resolved_old, ignore_errors=True)
                        parent = resolved_old.parent
                        if parent != resolved_root:
                            try:
                                parent.rmdir()
                            except OSError:
                                pass
                except OSError:
                    pass
            return result
        except Exception:
            # Queue cancellation or any post-processing/indexing error must not
            # leave unindexed media behind in the permanent Library. Remove only
            # files created by this archive attempt; never delete pre-existing
            # media from the target directory.
            if not committed:
                for target in moved_targets:
                    try:
                        target.unlink(missing_ok=True)
                    except OSError:
                        pass
                if sidecar is not None and not sidecar_existed:
                    try:
                        sidecar.unlink(missing_ok=True)
                    except OSError:
                        pass
                if target_dir is not None:
                    try:
                        target_dir.rmdir()
                    except OSError:
                        pass
                    try:
                        parent = target_dir.parent
                        if parent != archive_root:
                            parent.rmdir()
                    except OSError:
                        pass
            raise
        finally:
            shutil.rmtree(stage, ignore_errors=True)

    @staticmethod
    def _unique_target(target: Path) -> Path:
        if not target.exists():
            return target
        stem = target.stem
        suffix = target.suffix
        counter = 2
        while True:
            candidate = target.with_name(f"{stem}__{counter}{suffix}")
            if not candidate.exists():
                return candidate
            counter += 1
