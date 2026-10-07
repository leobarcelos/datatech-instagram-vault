from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from dtiv.infrastructure.paths import AppPaths


@dataclass(slots=True, frozen=True)
class DestinationConfig:
    default_root: Path
    using_builtin_library: bool


class DownloadDestinationService:
    """Persists the default archive root without coupling it to the source tree.

    The built-in DTIV Library remains the fallback. A custom root becomes another
    physical Library root while database/provenance tracking continues normally.
    """

    def __init__(self, paths: AppPaths):
        self.paths = paths
        self.config_path = paths.root / "settings.json"

    def get(self) -> DestinationConfig:
        custom = self._read_custom_root()
        root = custom if custom is not None else self.paths.library
        return DestinationConfig(default_root=root, using_builtin_library=custom is None)

    def effective_root(self) -> Path:
        return self.get().default_root

    def set_default_root(self, root: Path | str) -> Path:
        path = Path(root).expanduser().resolve()
        path.mkdir(parents=True, exist_ok=True)
        payload = self._load_payload()
        payload["default_download_root"] = str(path)
        self._write_payload(payload)
        return path

    def reset_to_builtin(self) -> Path:
        payload = self._load_payload()
        payload.pop("default_download_root", None)
        self._write_payload(payload)
        return self.paths.library

    def _read_custom_root(self) -> Path | None:
        payload = self._load_payload()
        value = payload.get("default_download_root")
        if not value:
            return None
        return Path(str(value)).expanduser().resolve()

    def _load_payload(self) -> dict:
        if not self.config_path.exists():
            return {}
        try:
            data = json.loads(self.config_path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, json.JSONDecodeError):
            return {}

    def _write_payload(self, payload: dict) -> None:
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.config_path.with_suffix(".tmp")
        temp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        temp.replace(self.config_path)
