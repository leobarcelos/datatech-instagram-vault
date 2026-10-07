from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class FFmpegInfo:
    available: bool
    executable: str | None
    source: str
    version: str | None = None


class FFmpegLocator:
    """Resolve a usable FFmpeg executable without requiring global PATH setup.

    Resolution order:
    1. DTIV_FFMPEG environment override.
    2. A system ffmpeg on PATH.
    3. The executable bundled by imageio-ffmpeg.
    """

    @classmethod
    def discover(cls) -> FFmpegInfo:
        override = os.environ.get("DTIV_FFMPEG")
        if override:
            path = Path(override).expanduser()
            if path.exists():
                return cls._probe(str(path), "environment")

        system = shutil.which("ffmpeg")
        if system:
            info = cls._probe(system, "system")
            if info.available:
                return info

        try:
            import imageio_ffmpeg

            bundled = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            bundled = None

        if bundled:
            info = cls._probe(str(bundled), "bundled")
            if info.available:
                return info

        return FFmpegInfo(False, None, "unavailable", None)

    @staticmethod
    def _probe(executable: str, source: str) -> FFmpegInfo:
        try:
            completed = subprocess.run(
                [executable, "-version"],
                capture_output=True,
                text=True,
                timeout=8,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            return FFmpegInfo(False, executable, source, None)

        if completed.returncode != 0:
            return FFmpegInfo(False, executable, source, None)

        first_line = (completed.stdout or completed.stderr or "").splitlines()
        version = first_line[0].strip() if first_line else None
        return FFmpegInfo(True, executable, source, version)
