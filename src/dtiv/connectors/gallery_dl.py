from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

from dtiv.connectors.base import Extractor
from dtiv.connectors.common import deep_find, shortcode_from_url
from dtiv.connectors.session import BrowserSessionConfig
from dtiv.domain.errors import ExtractorError, MetadataIncomplete
from dtiv.domain.media import DownloadedMedia, NormalizedPost

_MEDIA_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".mp4", ".mkv", ".webm", ".mov", ".m4v"}
_VIDEO_EXT = {".mp4", ".mkv", ".webm", ".mov", ".m4v"}


class GalleryDlExtractor(Extractor):
    name = "gallery-dl"
    module_name = "gallery_dl"

    def __init__(self, session: BrowserSessionConfig | None = None):
        self.session = session or BrowserSessionConfig.from_env()

    def available(self) -> bool:
        return importlib.util.find_spec(self.module_name) is not None

    def _command(self, *args: str) -> list[str]:
        return [
            sys.executable,
            "-m",
            self.module_name,
            *self.session.gallery_dl_args(),
            *args,
        ]

    def inspect(self, url: str) -> NormalizedPost:
        if not self.available():
            raise ExtractorError(
                "gallery-dl não está instalado no ambiente Python do DTIV. "
                "Feche a aplicação e execute run_dtiv.bat novamente."
            )
        proc = subprocess.run(
            self._command("--dump-json", url),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=90,
        )
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout).strip()
            if self.session.browser:
                detail = f"{detail}\n\n{self.session.auth_help()}".strip()
            raise ExtractorError(detail or "gallery-dl falhou ao analisar a URL.")

        raw = self._parse_json_output(proc.stdout)
        username = deep_find(
            raw,
            ["username", "owner_username", "user_name", "account_name", "screen_name"],
        )
        caption = deep_find(raw, ["description", "caption", "content", "text"])
        display_name = deep_find(raw, ["fullname", "full_name", "display_name", "owner_fullname"])
        shortcode = deep_find(raw, ["post_shortcode", "shortcode", "code"])

        preview_url = deep_find(raw, ["display_url", "thumbnail_url", "preview_url", "image_url", "url"])
        sidecar = deep_find(raw, ["sidecar_media", "carousel_media"])
        if isinstance(sidecar, list) and sidecar:
            media_count = len(sidecar)
            media_type = "carousel"
        else:
            media_count = 1
            is_video = deep_find(raw, ["is_video", "video_url", "video_versions"])
            typename = str(deep_find(raw, ["typename", "media_type", "type"]) or "").lower()
            media_type = "video" if bool(is_video) or "video" in typename or "reel" in typename else "image"

        post = NormalizedPost(
            source_url=url,
            shortcode=str(shortcode or shortcode_from_url(url)),
            username=str(username or "unknown_user"),
            caption=str(caption) if caption else None,
            display_name=str(display_name) if display_name else None,
            extractor=self.name,
            auth_source=self.session.label,
            preview_url=str(preview_url) if isinstance(preview_url, str) else None,
            media_type=media_type,
            media_count=media_count,
            raw_metadata={"gallery_dl": raw},
        )
        if not post.has_valid_identity:
            raise MetadataIncomplete(
                "O Instagram respondeu, mas não informou o username do autor. "
                "O DTIV não vai arquivar o post como @unknown_user.\n\n"
                + self.session.auth_help()
            )
        return post

    def download(self, url: str, destination: Path) -> list[DownloadedMedia]:
        if not self.available():
            raise ExtractorError(
                "gallery-dl não está instalado no ambiente Python do DTIV. "
                "Feche a aplicação e execute run_dtiv.bat novamente."
            )
        destination.mkdir(parents=True, exist_ok=True)
        before = {p.resolve() for p in destination.rglob("*") if p.is_file()}
        proc = subprocess.run(
            self._command("--destination", str(destination), url),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=600,
        )
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout).strip()
            if self.session.browser:
                detail = f"{detail}\n\n{self.session.auth_help()}".strip()
            raise ExtractorError(detail or "gallery-dl falhou durante o download.")

        files = [
            p for p in destination.rglob("*")
            if p.is_file() and p.resolve() not in before and p.suffix.lower() in _MEDIA_EXT
        ]
        files.sort(key=lambda p: str(p).lower())
        if not files:
            raise ExtractorError("gallery-dl terminou sem produzir arquivos de mídia.")
        return [
            DownloadedMedia(
                source_path=path,
                media_type="video" if path.suffix.lower() in _VIDEO_EXT else "image",
                position=index,
            )
            for index, path in enumerate(files, start=1)
        ]

    @staticmethod
    def _parse_json_output(output: str):
        output = output.strip()
        if not output:
            raise ExtractorError("gallery-dl não retornou metadados.")

        # Current gallery-dl normally emits one JSON document, often a nested
        # list of messages. Parse the whole document first so pretty-printed
        # output does not get broken into invalid line fragments.
        try:
            return json.loads(output)
        except json.JSONDecodeError:
            pass

        candidates = []
        for line in output.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                candidates.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        if not candidates:
            raise ExtractorError("Não foi possível interpretar os metadados do gallery-dl.")
        return candidates
