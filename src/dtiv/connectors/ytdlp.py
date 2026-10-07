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


class YtDlpExtractor(Extractor):
    name = "yt-dlp"
    module_name = "yt_dlp"

    def __init__(self, session: BrowserSessionConfig | None = None):
        self.session = session or BrowserSessionConfig.from_env()

    def available(self) -> bool:
        return importlib.util.find_spec(self.module_name) is not None

    def _command(self, *args: str) -> list[str]:
        return [
            sys.executable,
            "-m",
            self.module_name,
            *self.session.ytdlp_args(),
            *args,
        ]

    def inspect(self, url: str) -> NormalizedPost:
        if not self.available():
            raise ExtractorError(
                "yt-dlp não está instalado no ambiente Python do DTIV. "
                "Feche a aplicação e execute run_dtiv.bat novamente."
            )
        proc = subprocess.run(
            self._command("--dump-single-json", "--skip-download", url),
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
            raise ExtractorError(detail or "yt-dlp falhou ao analisar a URL.")
        try:
            raw = json.loads(proc.stdout)
        except json.JSONDecodeError as exc:
            raise ExtractorError("Não foi possível interpretar os metadados do yt-dlp.") from exc

        username = deep_find(
            raw,
            ["uploader_id", "uploader", "channel_id", "channel", "username", "creator"],
        )
        caption = deep_find(raw, ["description", "caption", "title"])
        entries = raw.get("entries") if isinstance(raw, dict) else None
        media_count = len(entries) if isinstance(entries, list) and entries else 1
        media_type = "carousel" if media_count > 1 else "video"
        preview_url = deep_find(raw, ["thumbnail", "thumbnail_url", "display_url"])
        post = NormalizedPost(
            source_url=url,
            shortcode=str(deep_find(raw, ["id", "display_id", "shortcode"]) or shortcode_from_url(url)),
            username=str(username or "unknown_user"),
            caption=str(caption) if caption else None,
            display_name=str(deep_find(raw, ["uploader", "channel", "creator"]) or "") or None,
            extractor=self.name,
            auth_source=self.session.label,
            preview_url=str(preview_url) if isinstance(preview_url, str) else None,
            media_type=media_type,
            media_count=media_count,
            raw_metadata={"yt_dlp": raw},
        )
        if not post.has_valid_identity:
            raise MetadataIncomplete(
                "O yt-dlp não retornou o username do autor; o DTIV recusou metadata incompleta.\n\n"
                + self.session.auth_help()
            )
        return post

    def download(self, url: str, destination: Path) -> list[DownloadedMedia]:
        if not self.available():
            raise ExtractorError(
                "yt-dlp não está instalado no ambiente Python do DTIV. "
                "Feche a aplicação e execute run_dtiv.bat novamente."
            )
        destination.mkdir(parents=True, exist_ok=True)
        before = {p.resolve() for p in destination.rglob("*") if p.is_file()}
        template = str(destination / "%(id)s_%(autonumber)02d.%(ext)s")
        proc = subprocess.run(
            self._command("-o", template, url),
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
            raise ExtractorError(detail or "yt-dlp falhou durante o download.")
        files = [
            p for p in destination.rglob("*")
            if p.is_file() and p.resolve() not in before and p.suffix.lower() in _MEDIA_EXT
        ]
        files.sort(key=lambda p: str(p).lower())
        if not files:
            raise ExtractorError("yt-dlp terminou sem produzir arquivos de mídia.")
        return [
            DownloadedMedia(
                source_path=path,
                media_type="video" if path.suffix.lower() in _VIDEO_EXT else "image",
                position=index,
            )
            for index, path in enumerate(files, start=1)
        ]
