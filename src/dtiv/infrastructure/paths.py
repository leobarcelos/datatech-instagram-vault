from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AppPaths:
    root: Path
    database: Path
    library: Path
    thumbnails: Path
    cache: Path
    imports: Path
    logs: Path
    backups: Path
    staging: Path
    reference_previews: Path

    @classmethod
    def discover(cls, root: Path | None = None) -> "AppPaths":
        if root is None:
            env_root = os.environ.get("DTIV_DATA_DIR")
            if env_root:
                root = Path(env_root)
            elif os.name == "nt":
                base = Path(os.environ.get("LOCALAPPDATA", Path.home()))
                root = base / "DataTech" / "DTIV"
            else:
                root = Path.home() / ".local" / "share" / "datatech" / "dtiv"

        root = root.expanduser().resolve()
        return cls(
            root=root,
            database=root / "Database",
            library=root / "Library" / "instagram",
            thumbnails=root / "Thumbnails",
            cache=root / "Cache",
            imports=root / "Imports",
            logs=root / "Logs",
            backups=root / "Backups",
            staging=root / "Cache" / "staging",
            reference_previews=root / "Reference Previews",
        )

    def ensure(self) -> None:
        for path in (
            self.root,
            self.database,
            self.library,
            self.thumbnails,
            self.cache,
            self.imports,
            self.logs,
            self.backups,
            self.staging,
            self.reference_previews,
        ):
            path.mkdir(parents=True, exist_ok=True)
