from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    pass


class Database:
    def __init__(self, sqlite_path: Path):
        sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        self.sqlite_path = sqlite_path
        self.engine = create_engine(
            f"sqlite:///{sqlite_path.as_posix()}",
            future=True,
            connect_args={"check_same_thread": False},
        )
        self._factory = sessionmaker(bind=self.engine, expire_on_commit=False, future=True)

    def create_schema_for_dev(self) -> None:
        # Alembic owns schema evolution. This is intentionally kept as a dev/test safety net.
        from dtiv.infrastructure import models  # noqa: F401

        Base.metadata.create_all(self.engine)
        # Dev-build compatibility for users carrying forward a database created
        # before Alembic was wired into the Windows launcher. create_all() does
        # not add columns to existing tables, so apply tiny additive migrations
        # explicitly and keep the matching Alembic revision for packaged builds.
        inspector = inspect(self.engine)
        if "download_jobs" in inspector.get_table_names():
            columns = {col["name"] for col in inspector.get_columns("download_jobs")}
            if "destination_root" not in columns:
                with self.engine.begin() as connection:
                    connection.exec_driver_sql("ALTER TABLE download_jobs ADD COLUMN destination_root TEXT")

    @contextmanager
    def session(self) -> Iterator[Session]:
        db = self._factory()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
