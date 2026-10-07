from __future__ import annotations

import re
import unicodedata
from pathlib import Path

_INVALID_WINDOWS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_WHITESPACE = re.compile(r"\s+")


def sanitize_component(value: str, fallback: str = "unknown") -> str:
    value = unicodedata.normalize("NFKC", value or "").strip().lstrip("@")
    value = _INVALID_WINDOWS.sub("_", value)
    value = _WHITESPACE.sub("_", value)
    value = value.rstrip(". ")
    return value[:120] or fallback


def canonical_filename(username: str, shortcode: str, position: int, source: Path, total: int) -> str:
    user = sanitize_component(username, "unknown_user")
    code = sanitize_component(shortcode, "unknown_post")
    ext = source.suffix.lower() or ".bin"
    if total <= 1:
        return f"{user}_{code}{ext}"
    return f"{user}_{code}_{position:02d}{ext}"
