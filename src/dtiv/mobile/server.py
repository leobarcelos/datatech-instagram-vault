from __future__ import annotations

import asyncio
import io
import socket
import threading
from dataclasses import asdict
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests
import uvicorn
from fastapi import Depends, FastAPI, Header, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from PIL import Image, ImageOps
from pydantic import BaseModel, Field

try:
    from zeroconf import ServiceInfo, Zeroconf
except ImportError:  # Mobile API must still run if discovery dependency is unavailable.
    ServiceInfo = None  # type: ignore[assignment]
    Zeroconf = None  # type: ignore[assignment]

from dtiv.application.collection_service import CollectionService
from dtiv.application.library_service import LibraryService
from dtiv.application.queue_service import QueueService
from dtiv.application.saved_service import SavedService
from dtiv.application.thumbnail_service import ThumbnailService
from dtiv.infrastructure.paths import AppPaths
from dtiv.mobile.access import MobileAccessConfig, PairedDevice

API_VERSION = "v1"
APP_VERSION = "0.2.0-test.4"
MAX_PAGE_SIZE = 200


class PairRequest(BaseModel):
    code: str = Field(min_length=6, max_length=6)
    device_name: str = Field(min_length=1, max_length=120)


class QueueRequest(BaseModel):
    url: str = Field(min_length=1, max_length=4096)
    destination_root: str | None = None


class PostIdsRequest(BaseModel):
    post_ids: list[int] = Field(default_factory=list, max_length=500)


class MobileAccessServer:
    """Stable v1 contract consumed by DTIV Mobile.

    The Desktop remains the source of truth. The API exposes DTOs and media
    URLs; clients never receive or open the SQLite database directly.
    """

    def __init__(
        self,
        config: MobileAccessConfig,
        saved: SavedService,
        collections: CollectionService,
        library: LibraryService,
        queue: QueueService,
        paths: AppPaths,
    ):
        self.config = config
        self.saved = saved
        self.collections = collections
        self.library = library
        self.queue = queue
        self.paths = paths
        self.saved_thumbnail_root = paths.thumbnails / "saved"
        self.saved_thumbnail_root.mkdir(parents=True, exist_ok=True)
        self.thumbnail_service = ThumbnailService(paths.thumbnails)
        self.app = self._create_app()
        self._server: uvicorn.Server | None = None
        self._thread: threading.Thread | None = None
        self.last_error: str | None = None
        self.discovery_error: str | None = None
        self._zeroconf = None
        self._service_info = None

    @property
    def running(self) -> bool:
        return bool(self._thread and self._thread.is_alive() and self._server and not self._server.should_exit)

    @property
    def discovery_running(self) -> bool:
        return self._zeroconf is not None and self._service_info is not None

    def start(self) -> None:
        if self.running:
            return
        self.last_error = None
        self.discovery_error = None
        config = uvicorn.Config(
            self.app,
            host="0.0.0.0",
            port=self.config.port(),
            log_level="warning",
            access_log=False,
        )
        self._server = uvicorn.Server(config)

        def runner() -> None:
            try:
                self._server.run()
            except Exception as exc:  # pragma: no cover
                self.last_error = str(exc)

        self._thread = threading.Thread(target=runner, name="DTIV-MobileAccess", daemon=True)
        self._thread.start()
        self._start_discovery()

    def stop(self) -> None:
        self._stop_discovery()
        if self._server is not None:
            self._server.should_exit = True
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        self._thread = None
        self._server = None


    def _start_discovery(self) -> None:
        """Advertise DTIV Mobile Access on the LAN using Bonjour/mDNS."""
        self._stop_discovery()
        try:
            if Zeroconf is None or ServiceInfo is None:
                raise RuntimeError("zeroconf package is not installed")
            host = socket.gethostname() or "dtiv"
            address = self.config.local_ipv4()
            service_type = "_dtiv._tcp.local."
            service_name = f"DTIV on {host}.{service_type}"
            properties = {
                b"api": API_VERSION.encode("utf-8"),
                b"version": APP_VERSION.encode("utf-8"),
                b"product": b"DataTech Instagram Vault",
            }
            info = ServiceInfo(
                service_type,
                service_name,
                addresses=[socket.inet_aton(address)],
                port=self.config.port(),
                properties=properties,
                server=f"{host}.local.",
            )
            zeroconf = Zeroconf()
            zeroconf.register_service(info)
            self._zeroconf = zeroconf
            self._service_info = info
        except Exception as exc:  # discovery is helpful, not required for API operation
            self.discovery_error = str(exc)
            self._stop_discovery()

    def _stop_discovery(self) -> None:
        zeroconf = self._zeroconf
        info = self._service_info
        self._zeroconf = None
        self._service_info = None
        if zeroconf is not None:
            try:
                if info is not None:
                    zeroconf.unregister_service(info)
            except Exception:
                pass
            try:
                zeroconf.close()
            except Exception:
                pass

    def _create_app(self) -> FastAPI:
        app = FastAPI(
            title="DTIV Mobile Access API",
            version=APP_VERSION,
            docs_url=None,
            redoc_url=None,
        )

        def require_device(authorization: str | None = Header(default=None)) -> PairedDevice:
            if not authorization or not authorization.startswith("Bearer "):
                raise HTTPException(status_code=401, detail={"code": "missing_token", "message": "Missing device token"})
            token = authorization.removeprefix("Bearer ").strip()
            device = self.config.authorize(token)
            if device is None:
                raise HTTPException(status_code=401, detail={"code": "invalid_token", "message": "Invalid or revoked device token"})
            return device

        @app.get("/api/v1/health")
        def health() -> dict[str, Any]:
            return {
                "app": "DataTech Instagram Vault",
                "api": "Mobile Access",
                "api_version": API_VERSION,
                "desktop_version": APP_VERSION,
                "status": "ok",
                "capabilities": ["saved", "collections", "library", "queue", "thumbnails", "queue_websocket", "mdns_discovery"],
            }

        @app.post("/api/v1/pair")
        def pair(request: PairRequest) -> dict[str, Any]:
            if not self.config.consume_pairing_code(request.code):
                raise HTTPException(status_code=403, detail={"code": "pairing_denied", "message": "Invalid or expired pairing code"})
            token, device = self.config.pair_device(request.device_name)
            return {"token": token, "device": self._public_device(device), "api_version": API_VERSION}

        @app.get("/api/v1/devices")
        def devices(_: PairedDevice = Depends(require_device)) -> dict[str, Any]:
            return {"items": [self._public_device(device) for device in self.config.list_devices()]}

        @app.get("/api/v1/saved")
        def saved(
            offset: int = Query(default=0, ge=0),
            limit: int = Query(default=200, ge=1, le=MAX_PAGE_SIZE),
            _: PairedDevice = Depends(require_device),
        ) -> dict[str, Any]:
            all_rows = self.saved.list_saved()
            rows = all_rows[offset: offset + limit]
            return self._page([self._saved_dto(row) for row in rows], offset, limit, len(all_rows))

        @app.get("/api/v1/collections")
        def collections(_: PairedDevice = Depends(require_device)) -> dict[str, Any]:
            rows = [asdict(row) for row in self.collections.list_collections()]
            return {"items": rows, "total": len(rows)}

        @app.get("/api/v1/collections/{collection_id}/posts")
        def collection_posts(
            collection_id: int,
            offset: int = Query(default=0, ge=0),
            limit: int = Query(default=200, ge=1, le=MAX_PAGE_SIZE),
            _: PairedDevice = Depends(require_device),
        ) -> dict[str, Any]:
            all_rows = self.collections.list_posts_for_collection(collection_id)
            rows = all_rows[offset: offset + limit]
            items = []
            for row in rows:
                item = asdict(row)
                item["thumbnail_url"] = f"/api/v1/posts/{row.post_id}/thumbnail"
                items.append(item)
            return self._page(items, offset, limit, len(all_rows))

        @app.post("/api/v1/collections/{collection_id}/posts")
        def add_collection_posts(collection_id: int, request: PostIdsRequest, _: PairedDevice = Depends(require_device)) -> dict[str, Any]:
            self.collections.add_posts(collection_id, request.post_ids)
            return {"ok": True, "count": len(set(request.post_ids))}

        @app.delete("/api/v1/collections/{collection_id}/posts")
        def remove_collection_posts(collection_id: int, request: PostIdsRequest, _: PairedDevice = Depends(require_device)) -> dict[str, Any]:
            self.collections.remove_posts(collection_id, request.post_ids)
            return {"ok": True, "count": len(set(request.post_ids))}

        @app.get("/api/v1/library")
        def library(
            offset: int = Query(default=0, ge=0),
            limit: int = Query(default=100, ge=1, le=MAX_PAGE_SIZE),
            _: PairedDevice = Depends(require_device),
        ) -> dict[str, Any]:
            all_rows = self.library.list_items()
            rows = all_rows[offset: offset + limit]
            items = []
            for row in rows:
                # Never make the mobile client depend on Windows filesystem paths.
                item = {
                    "post_id": row.post_id,
                    "username": row.username,
                    "shortcode": row.shortcode,
                    "permalink": row.permalink,
                    "caption": row.caption,
                    "archived_at": row.archived_at,
                    "media_count": row.media_count,
                    "media_types": list(row.media_types),
                    "thumbnail_url": f"/api/v1/posts/{row.post_id}/thumbnail",
                }
                items.append(item)
            return self._page(items, offset, limit, len(all_rows))

        @app.get("/api/v1/queue")
        def queue(
            offset: int = Query(default=0, ge=0),
            limit: int = Query(default=100, ge=1, le=MAX_PAGE_SIZE),
            _: PairedDevice = Depends(require_device),
        ) -> dict[str, Any]:
            all_rows = self.queue.list_jobs(limit=500)
            rows = all_rows[offset: offset + limit]
            return self._page([asdict(row) for row in rows], offset, limit, len(all_rows))

        @app.post("/api/v1/queue")
        def enqueue(request: QueueRequest, _: PairedDevice = Depends(require_device)) -> dict[str, Any]:
            job_id = self.queue.enqueue(request.url, request.destination_root)
            return {"ok": True, "job_id": job_id}

        @app.get("/api/v1/posts/{post_id}/thumbnail")
        def post_thumbnail(post_id: int, _: PairedDevice = Depends(require_device)):
            path = self._thumbnail_for_post(post_id)
            if path is None:
                raise HTTPException(status_code=404, detail={"code": "thumbnail_unavailable", "message": "Thumbnail is not available"})
            return FileResponse(path, media_type="image/jpeg", filename=f"dtiv-{post_id}.jpg")

        @app.websocket("/api/v1/ws/queue")
        async def queue_ws(websocket: WebSocket, token: str = Query(default="")):
            device = self.config.authorize(token) if token else None
            if device is None:
                await websocket.close(code=4401, reason="Invalid or revoked device token")
                return
            await websocket.accept()
            last_signature: tuple | None = None
            try:
                while True:
                    rows = self.queue.list_jobs(limit=200)
                    signature = tuple((row.id, row.status, row.attempt_count, row.finished_at, row.error_code) for row in rows)
                    if signature != last_signature:
                        await websocket.send_json({
                            "type": "queue.snapshot",
                            "api_version": API_VERSION,
                            "items": [asdict(row) for row in rows],
                        })
                        last_signature = signature
                    await asyncio.sleep(1.0)
            except WebSocketDisconnect:
                return

        return app

    def _saved_dto(self, row) -> dict[str, Any]:
        item = asdict(row)
        item["collection_ids"] = list(row.collection_ids)
        item["source_label"] = row.source_label
        item["thumbnail_url"] = f"/api/v1/posts/{row.post_id}/thumbnail"
        return item

    @staticmethod
    def _page(items: list[dict[str, Any]], offset: int, limit: int, total: int) -> dict[str, Any]:
        next_offset = offset + len(items)
        return {
            "items": items,
            "pagination": {
                "offset": offset,
                "limit": limit,
                "total": total,
                "has_more": next_offset < total,
                "next_offset": next_offset if next_offset < total else None,
            },
        }

    def _thumbnail_for_post(self, post_id: int) -> Path | None:
        # Saved cache is the preferred source because it exists before download.
        try:
            saved = self.saved.get_saved(post_id)
        except ValueError:
            saved = None
        if saved is not None:
            cached = self.saved_thumbnail_root / f"{saved.shortcode}.jpg"
            if cached.exists() and cached.stat().st_size > 0:
                return cached
            if saved.preview_url:
                fetched = self._cache_remote_preview(saved.preview_url, cached)
                if fetched:
                    return fetched

        # Archived content can always generate a local preview without exposing
        # its filesystem path to the client.
        for row in self.library.list_items():
            if row.post_id != post_id:
                continue
            existing = self.paths.thumbnails / f"post_{post_id}.jpg"
            if existing.exists() and existing.stat().st_size > 0:
                return existing
            if row.preview_media_path:
                return self.thumbnail_service.get_or_create(row.preview_media_path, f"post_{post_id}")
        return None

    @staticmethod
    def _cache_remote_preview(url: str, target: Path) -> Path | None:
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            return None
        try:
            response = requests.get(
                url,
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=12,
                stream=True,
            )
            response.raise_for_status()
            payload = response.content
            if not payload or len(payload) > 15 * 1024 * 1024:
                return None
            with Image.open(io.BytesIO(payload)) as image:
                image = ImageOps.exif_transpose(image).convert("RGB")
                image.thumbnail((640, 640), Image.Resampling.LANCZOS)
                target.parent.mkdir(parents=True, exist_ok=True)
                image.save(target, "JPEG", quality=86, optimize=True)
            return target
        except (requests.RequestException, OSError, ValueError):
            return None

    @staticmethod
    def _public_device(device: PairedDevice) -> dict[str, Any]:
        return {
            "device_id": device.device_id,
            "name": device.name,
            "created_at": device.created_at,
            "last_seen_at": device.last_seen_at,
        }
