from __future__ import annotations

import re
from collections.abc import Iterable

from dtiv.domain.errors import InvalidInstagramUrl

_SHORTCODE = re.compile(r"instagram\.com/(?:p|reel|tv)/([^/?#]+)", re.IGNORECASE)


def shortcode_from_url(url: str) -> str:
    match = _SHORTCODE.search(url)
    if not match:
        raise InvalidInstagramUrl("A URL não contém um shortcode de post/reel reconhecível.")
    return match.group(1)


def deep_find(data, keys: Iterable[str]):
    wanted = {key.lower() for key in keys}
    if isinstance(data, dict):
        for key, value in data.items():
            if str(key).lower() in wanted and value not in (None, "", [], {}):
                return value
        for value in data.values():
            found = deep_find(value, wanted)
            if found not in (None, "", [], {}):
                return found
    elif isinstance(data, list):
        for value in data:
            found = deep_find(value, wanted)
            if found not in (None, "", [], {}):
                return found
    return None
