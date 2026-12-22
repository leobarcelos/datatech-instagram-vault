from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable
from pathlib import Path

from sqlalchemy import select

from dtiv.application.archive_service import ArchiveService
from dtiv.infrastructure.database import Database
from dtiv.infrastructure.models import DownloadJob


QUEUE_STAGES = ("QUEUED", "RESOLVING", "DOWNLOADING", "POSTPROCESSING", "INDEXING")
RUNNING_STAGES = ("RESOLVING", "DOWNLOADING", "POSTPROCESSING", "INDEXING")
TERMINAL_STATES = ("COMPLETED", "FAILED", "CANCELLED")


def utcnow():
    return datetime.now(timezone.utc)


class QueueCancelled(RuntimeError):
    pass


@dataclass(slots=True)
class QueueRow:
    id: int
    source_url: str
    status: str
    extractor: str | None
    attempt_count: int
    error_code: str | None
    error_message: str | None
    created_at: str
    started_at: str | None
    finished_at: str | None
    destination_root: str | None


class QueueService:
    def __init__(self, db: Database, archive_service: ArchiveService):
        self.db = db
        self.archive_service = archive_service

    def enqueue(self, url: str, destination_root: Path | str | None = None) -> int:
        url = url.strip()
        if not url:
            raise ValueError("A URL não pode estar vazia.")

        normalized_destination = str(Path(destination_root).expanduser().resolve()) if destination_root else None

        with self.db.session() as session:
            existing = session.scalar(
                select(DownloadJob)
                .where(
                    DownloadJob.source_url == url,
                    DownloadJob.destination_root == normalized_destination,
                    DownloadJob.status.in_(QUEUE_STAGES),
                )
                .order_by(DownloadJob.id.desc())
            )
            if existing is not None:
                return existing.id

            job = DownloadJob(source_url=url, destination_root=normalized_destination, status="QUEUED")
            session.add(job)
            session.flush()
            return job.id

    def list_jobs(self, limit: int = 500) -> list[QueueRow]:
        with self.db.session() as session:
            jobs = session.scalars(
                select(DownloadJob).order_by(DownloadJob.id.desc()).limit(limit)
            ).all()
            return [self._to_row(job) for job in jobs]

    def next_queued_job_id(self) -> int | None:
        with self.db.session() as session:
            job = session.scalar(
                select(DownloadJob)
                .where(DownloadJob.status == "QUEUED")
                .order_by(DownloadJob.id.asc())
            )
            return job.id if job is not None else None

    def recover_interrupted(self) -> int:
        recovered = 0
        with self.db.session() as session:
            jobs = session.scalars(
                select(DownloadJob).where(DownloadJob.status.in_(RUNNING_STAGES))
            ).all()
            for job in jobs:
                job.status = "QUEUED"
                job.started_at = None
                job.finished_at = None
                job.error_code = None
                job.error_message = None
                recovered += 1
        return recovered

    def cancel(self, job_id: int) -> bool:
        with self.db.session() as session:
            job = session.get(DownloadJob, job_id)
            if job is None or job.status in {"COMPLETED", "CANCELLED"}:
                return False
            job.status = "CANCELLED"
            job.finished_at = utcnow()
            job.error_code = None
            job.error_message = None
            return True

    def retry(self, job_id: int) -> bool:
        with self.db.session() as session:
            job = session.get(DownloadJob, job_id)
            if job is None or job.status not in {"FAILED", "CANCELLED"}:
                return False
            job.status = "QUEUED"
            job.started_at = None
            job.finished_at = None
            job.error_code = None
            job.error_message = None
            return True

    def retry_all_failed(self) -> int:
        """Requeue every failed job without duplicating Queue rows."""
        changed = 0
        with self.db.session() as session:
            jobs = session.scalars(
                select(DownloadJob).where(DownloadJob.status == "FAILED")
            ).all()
            for job in jobs:
                job.status = "QUEUED"
                job.started_at = None
                job.finished_at = None
                job.error_code = None
                job.error_message = None
                changed += 1
        return changed

    def process_job(self, job_id: int, status_callback: Callable[[str], None] | None = None):
        with self.db.session() as session:
            job = session.get(DownloadJob, job_id)
            if job is None:
                raise ValueError(f"Job #{job_id} não existe.")
            if job.status == "CANCELLED":
                return None
            url = job.source_url
            destination_root = job.destination_root
            job.attempt_count += 1
            job.started_at = utcnow()
            job.finished_at = None
            job.error_code = None
            job.error_message = None
            job.status = "RESOLVING"

        def progress(status: str):
            if self.is_cancelled(job_id):
                raise QueueCancelled(f"Job #{job_id} cancelado.")
            self._set_status(job_id, status)
            if status_callback is not None:
                status_callback(status)

        try:
            if status_callback is not None:
                status_callback("RESOLVING")
            post = self.archive_service.archive_url(url, progress=progress, destination_root=destination_root)
            if self.is_cancelled(job_id):
                return None
            with self.db.session() as session:
                job = session.get(DownloadJob, job_id)
                if job is not None:
                    job.status = "COMPLETED"
                    job.finished_at = utcnow()
                    job.error_code = None
                    job.error_message = None
            if status_callback is not None:
                status_callback("COMPLETED")
            return post
        except QueueCancelled:
            # cancel() already persists the terminal state. If cancellation was
            # detected between stages, make sure the state is still terminal.
            with self.db.session() as session:
                job = session.get(DownloadJob, job_id)
                if job is not None and job.status != "COMPLETED":
                    job.status = "CANCELLED"
                    job.finished_at = utcnow()
            if status_callback is not None:
                status_callback("CANCELLED")
            return None
        except Exception as exc:
            with self.db.session() as session:
                job = session.get(DownloadJob, job_id)
                if job is not None and job.status != "CANCELLED":
                    job.status = "FAILED"
                    job.finished_at = utcnow()
                    job.error_code = type(exc).__name__
                    job.error_message = str(exc)
            if status_callback is not None:
                status_callback("FAILED")
            raise

    def is_cancelled(self, job_id: int) -> bool:
        with self.db.session() as session:
            job = session.get(DownloadJob, job_id)
            return job is not None and job.status == "CANCELLED"

    def _set_status(self, job_id: int, status: str):
        with self.db.session() as session:
            job = session.get(DownloadJob, job_id)
            if job is None or job.status == "CANCELLED":
                return
            job.status = status

    @staticmethod
    def _to_row(job: DownloadJob) -> QueueRow:
        def fmt(value):
            return value.isoformat(timespec="seconds") if value is not None else None

        return QueueRow(
            id=job.id,
            source_url=job.source_url,
            status=job.status,
            extractor=job.extractor,
            attempt_count=job.attempt_count,
            error_code=job.error_code,
            error_message=job.error_message,
            created_at=fmt(job.created_at) or "",
            started_at=fmt(job.started_at),
            finished_at=fmt(job.finished_at),
            destination_root=job.destination_root,
        )
