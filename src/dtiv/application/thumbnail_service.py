from __future__ import annotations

import subprocess
from pathlib import Path

from PIL import Image, ImageOps

from dtiv.infrastructure.ffmpeg import FFmpegInfo, FFmpegLocator


class ThumbnailService:
    """Creates persistent preview thumbnails for the Library.

    Images are handled through Pillow. Videos use the FFmpeg locator, which can
    resolve either a system installation or DTIV's bundled imageio-ffmpeg binary.
    """

    def __init__(
        self,
        cache_root: Path,
        size: tuple[int, int] = (320, 320),
        ffmpeg_info: FFmpegInfo | None = None,
    ):
        self.cache_root = cache_root
        self.size = size
        self.cache_root.mkdir(parents=True, exist_ok=True)
        self.ffmpeg_info = ffmpeg_info or FFmpegLocator.discover()

    def get_or_create(self, source: str | Path, key: str) -> Path | None:
        source = Path(source)
        if not source.exists() or not source.is_file():
            return None

        target = self.cache_root / f"{key}.jpg"
        if target.exists() and target.stat().st_size > 0:
            return target

        suffix = source.suffix.lower()
        if suffix in {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif"}:
            return self._from_image(source, target)
        if suffix in {".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi"}:
            return self._from_video(source, target)
        return None

    def _from_image(self, source: Path, target: Path) -> Path | None:
        try:
            with Image.open(source) as image:
                image = ImageOps.exif_transpose(image).convert("RGB")
                image.thumbnail(self.size, Image.Resampling.LANCZOS)
                canvas = Image.new("RGB", self.size, "#222222")
                x = (self.size[0] - image.width) // 2
                y = (self.size[1] - image.height) // 2
                canvas.paste(image, (x, y))
                canvas.save(target, "JPEG", quality=86, optimize=True)
            return target
        except (OSError, ValueError):
            return None

    def _from_video(self, source: Path, target: Path) -> Path | None:
        ffmpeg = self.ffmpeg_info.executable if self.ffmpeg_info.available else None
        if not ffmpeg:
            return None

        # Try one second first, then a near-zero frame for very short clips.
        for seek in ("00:00:01", "00:00:00.100"):
            command = [
                ffmpeg,
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-ss",
                seek,
                "-i",
                str(source),
                "-frames:v",
                "1",
                "-vf",
                (
                    f"scale={self.size[0]}:{self.size[1]}:force_original_aspect_ratio=decrease,"
                    f"pad={self.size[0]}:{self.size[1]}:(ow-iw)/2:(oh-ih)/2"
                ),
                str(target),
            ]
            try:
                completed = subprocess.run(command, capture_output=True, text=True, timeout=45)
            except (OSError, subprocess.TimeoutExpired):
                return None
            if completed.returncode == 0 and target.exists() and target.stat().st_size > 0:
                return target
            target.unlink(missing_ok=True)
        return None
