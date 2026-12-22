from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from pathlib import Path

from dtiv.infrastructure.paths import AppPaths


@dataclass(slots=True)
class StorageVolume:
    id: str
    name: str
    mount_path: str
    role: str
    online: bool


class StorageManager:
    """Safe storage/cache operations and logical volume registry.

    Cache cleanup is intentionally limited to regenerable files. Persistent
    Reference Previews are never touched by these methods.
    """

    def __init__(self, paths: AppPaths):
        self.paths = paths
        self.config_path = paths.root / "storage_volumes.json"

    @staticmethod
    def _size(path: Path) -> int:
        if not path.exists():
            return 0
        total = 0
        for item in path.rglob("*"):
            try:
                if item.is_file():
                    total += item.stat().st_size
            except OSError:
                pass
        return total

    @staticmethod
    def format_bytes(value: int) -> str:
        size = float(max(0, value))
        for unit in ("B", "KB", "MB", "GB", "TB"):
            if size < 1024 or unit == "TB":
                return f"{size:.1f} {unit}" if unit != "B" else f"{int(size)} B"
            size /= 1024
        return f"{size:.1f} TB"

    def sizes(self) -> dict[str, int]:
        return {
            "thumbnails": self._size(self.paths.thumbnails),
            "cache": self._size(self.paths.cache),
            "reference_previews": self._size(self.paths.reference_previews),
        }

    def _clear_children(self, root: Path) -> int:
        before = self._size(root)
        if root.exists():
            for child in root.iterdir():
                try:
                    if child.is_dir():
                        shutil.rmtree(child)
                    else:
                        child.unlink(missing_ok=True)
                except OSError:
                    pass
        root.mkdir(parents=True, exist_ok=True)
        return max(0, before - self._size(root))

    def clear_temporary_cache(self) -> int:
        return self._clear_children(self.paths.cache)

    def clear_thumbnail_cache(self) -> int:
        return self._clear_children(self.paths.thumbnails)

    def clean_orphaned_cache(self) -> int:
        """Remove zero-byte and stale temp files only; never persistent previews."""
        freed = 0
        for root in (self.paths.cache, self.paths.thumbnails):
            if not root.exists():
                continue
            for item in root.rglob("*"):
                try:
                    if item.is_file() and (item.stat().st_size == 0 or item.suffix.lower() in {".tmp", ".part"}):
                        freed += item.stat().st_size
                        item.unlink(missing_ok=True)
                except OSError:
                    pass
        return freed

    def volumes(self) -> list[StorageVolume]:
        payload = []
        if self.config_path.exists():
            try:
                payload = json.loads(self.config_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                payload = []
        primary = StorageVolume(
            id="LOCAL_PRIMARY",
            name="DTIV Local Primary",
            mount_path=str(self.paths.root),
            role="PRIMARY",
            online=self.paths.root.exists(),
        )
        result = [primary]
        for row in payload if isinstance(payload, list) else []:
            mount = str(row.get("mount_path") or "")
            if not mount:
                continue
            result.append(StorageVolume(
                id=str(row.get("id") or "EXTERNAL"),
                name=str(row.get("name") or "External Storage"),
                mount_path=mount,
                role=str(row.get("role") or "ARCHIVE"),
                online=Path(mount).expanduser().exists(),
            ))
        return result

    def set_external_volume(self, mount_path: str, name: str = "DTIV External Storage") -> None:
        mount = str(Path(mount_path).expanduser())
        payload = [{"id": "EXTERNAL_ARCHIVE", "name": name, "mount_path": mount, "role": "ARCHIVE"}]
        self.config_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def clear_external_volume(self) -> None:
        self.config_path.unlink(missing_ok=True)
