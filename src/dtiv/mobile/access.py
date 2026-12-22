from __future__ import annotations

import hashlib
import json
import secrets
import socket
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

from dtiv.infrastructure.paths import AppPaths


def utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass(slots=True, frozen=True)
class PairedDevice:
    device_id: str
    name: str
    token_hash: str
    created_at: str
    last_seen_at: str | None = None


class MobileAccessConfig:
    """Persist Mobile Access settings without exposing raw device tokens."""

    def __init__(self, paths: AppPaths):
        self.paths = paths
        self.config_path = paths.root / "settings.json"
        self._lock = Lock()
        self._pairing_code: str | None = None

    def enabled(self) -> bool:
        return bool(self._load().get("mobile_access_enabled", False))

    def set_enabled(self, enabled: bool) -> None:
        payload = self._load()
        payload["mobile_access_enabled"] = bool(enabled)
        self._write(payload)

    def port(self) -> int:
        value = self._load().get("mobile_access_port", 8787)
        try:
            port = int(value)
        except (TypeError, ValueError):
            port = 8787
        return port if 1024 <= port <= 65535 else 8787

    def set_port(self, port: int) -> None:
        if not 1024 <= int(port) <= 65535:
            raise ValueError("Mobile Access port must be between 1024 and 65535.")
        payload = self._load()
        payload["mobile_access_port"] = int(port)
        self._write(payload)

    def generate_pairing_code(self) -> str:
        with self._lock:
            self._pairing_code = f"{secrets.randbelow(1_000_000):06d}"
            return self._pairing_code

    def consume_pairing_code(self, code: str) -> bool:
        with self._lock:
            valid = self._pairing_code is not None and secrets.compare_digest(self._pairing_code, code.strip())
            if valid:
                self._pairing_code = None
            return valid

    def pair_device(self, name: str) -> tuple[str, PairedDevice]:
        clean_name = " ".join(name.strip().split())[:120] or "DTIV Mobile Device"
        raw_token = secrets.token_urlsafe(32)
        token_hash = self.hash_token(raw_token)
        device = PairedDevice(
            device_id=secrets.token_hex(8),
            name=clean_name,
            token_hash=token_hash,
            created_at=utcnow_iso(),
        )
        payload = self._load()
        devices = [item for item in payload.get("mobile_access_devices", []) if isinstance(item, dict)]
        devices.append(asdict(device))
        payload["mobile_access_devices"] = devices
        self._write(payload)
        return raw_token, device

    def list_devices(self) -> list[PairedDevice]:
        devices: list[PairedDevice] = []
        for item in self._load().get("mobile_access_devices", []):
            if not isinstance(item, dict):
                continue
            try:
                devices.append(PairedDevice(**item))
            except TypeError:
                continue
        return devices

    def revoke_device(self, device_id: str) -> bool:
        payload = self._load()
        old = [item for item in payload.get("mobile_access_devices", []) if isinstance(item, dict)]
        new = [item for item in old if item.get("device_id") != device_id]
        payload["mobile_access_devices"] = new
        self._write(payload)
        return len(new) != len(old)

    def authorize(self, raw_token: str) -> PairedDevice | None:
        token_hash = self.hash_token(raw_token)
        for device in self.list_devices():
            if secrets.compare_digest(device.token_hash, token_hash):
                self._touch(device.device_id)
                return device
        return None

    def _touch(self, device_id: str) -> None:
        payload = self._load()
        changed = False
        for item in payload.get("mobile_access_devices", []):
            if isinstance(item, dict) and item.get("device_id") == device_id:
                item["last_seen_at"] = utcnow_iso()
                changed = True
                break
        if changed:
            self._write(payload)

    @staticmethod
    def hash_token(raw_token: str) -> str:
        return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()

    @staticmethod
    def local_ipv4() -> str:
        # No packet is sent; UDP connect is used only to ask the OS which local
        # interface it would choose. Fall back to hostname/loopback safely.
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.connect(("192.0.2.1", 80))
            return str(sock.getsockname()[0])
        except OSError:
            try:
                return socket.gethostbyname(socket.gethostname())
            except OSError:
                return "127.0.0.1"
        finally:
            sock.close()

    def endpoint(self) -> str:
        return f"http://{self.local_ipv4()}:{self.port()}"

    def _load(self) -> dict:
        if not self.config_path.exists():
            return {}
        try:
            data = json.loads(self.config_path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, json.JSONDecodeError):
            return {}

    def _write(self, payload: dict) -> None:
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.config_path.with_suffix(".tmp")
        temp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        temp.replace(self.config_path)
