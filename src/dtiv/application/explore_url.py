from __future__ import annotations

import re
from urllib.parse import urlparse, urlunparse

_POST_RE = re.compile(r"^/(?:p|reel|reels|tv)/([A-Za-z0-9_-]+)/?$")


def canonical_instagram_post_url(raw_url: str) -> str | None:
    """Return a canonical Instagram post/reel URL or None for non-post pages."""
    if not raw_url:
        return None
    try:
        parsed = urlparse(raw_url.strip())
    except ValueError:
        return None
    host = (parsed.hostname or "").lower()
    if host not in {"instagram.com", "www.instagram.com"}:
        return None
    path = parsed.path.rstrip("/") + "/"
    match = _POST_RE.match(path)
    if not match:
        return None
    kind = path.strip("/").split("/", 1)[0]
    if kind == "reels":
        kind = "reel"
    shortcode = match.group(1)
    return urlunparse(("https", "www.instagram.com", f"/{kind}/{shortcode}/", "", "", ""))


def instagram_shortcode(raw_url: str) -> str | None:
    canonical = canonical_instagram_post_url(raw_url)
    if canonical is None:
        return None
    return canonical.rstrip("/").rsplit("/", 1)[-1]
