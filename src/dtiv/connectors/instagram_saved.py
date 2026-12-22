from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from typing import Callable
from urllib.parse import urlparse

import requests

from dtiv.connectors.session import BrowserSessionConfig
from dtiv.domain.errors import ExtractorError
from dtiv.domain.saved import RemoteInstagramCollection, RemoteSavedMedia, RemoteSavedPost, SavedSyncPayload


class InstagramSavedConnector:
    """Read the authenticated account's Saved feed without downloading originals.

    Instagram's private web routes change frequently. The connector therefore:
    - keeps all Instagram-specific request logic outside DTIV Core;
    - mirrors the current request headers used by gallery-dl's Instagram REST API;
    - tries more than one compatible host/path for Saved and Collections;
    - treats collection-name discovery as best-effort so a collection-list outage
      does not make the entire Saved index unusable.

    Browser cookies are read in memory and DTIV never stores the Instagram password.
    """

    ROOT = "https://www.instagram.com"

    # The first route matches gallery-dl's current InstagramRestAPI.user_saved().
    # i.instagram.com fallbacks are intentionally isolated here because Instagram
    # sometimes rolls web/private endpoints independently.
    SAVED_ENDPOINTS = (
        "https://www.instagram.com/api/v1/feed/saved/posts/",
        "https://i.instagram.com/api/v1/feed/saved/",
        "https://i.instagram.com/api/v1/feed/saved/posts/",
        "https://www.instagram.com/api/v1/feed/saved/all/",
    )
    COLLECTIONS_ENDPOINTS = (
        "https://www.instagram.com/api/v1/collections/list/",
        "https://i.instagram.com/api/v1/collections/list/",
    )

    def __init__(
        self,
        session: BrowserSessionConfig | None = None,
        http: requests.Session | None = None,
        request_pause: float = 1.25,
    ):
        self.session_config = session or BrowserSessionConfig.from_env()
        self._http = http
        self.request_pause = max(0.0, float(request_pause))
        self._www_claim = "0"
        self._csrf_token = ""
        self.last_collection_warning: str | None = None

    def sync(
        self,
        *,
        max_posts: int | None = None,
        progress: Callable[[int, int], None] | None = None,
        start_cursor: str | None = None,
    ) -> SavedSyncPayload:
        http = self._http or self._build_http_session()

        # Saved is the primary resource. Do not let collection-name discovery
        # prevent the user from browsing All Saved.
        posts, complete, pages, next_cursor = self._fetch_saved_posts(
            http, max_posts=max_posts, progress=progress, start_cursor=start_cursor
        )

        try:
            collections = self._fetch_collections(http)
            self.last_collection_warning = None
        except ExtractorError as exc:
            self.last_collection_warning = str(exc)
            collections = self._placeholder_collections(posts)

        # A collection may be referenced by a saved item before it appears in the
        # collection-list response. Preserve that relationship with a placeholder.
        known = {item.external_id for item in collections}
        missing_ids = sorted(
            {
                collection_id
                for post in posts
                for collection_id in post.collection_ids
                if collection_id and collection_id not in known
            }
        )
        collections.extend(
            RemoteInstagramCollection(collection_id, f"Collection {collection_id}", None)
            for collection_id in missing_ids
        )

        return SavedSyncPayload(tuple(collections), tuple(posts), complete, pages, next_cursor)

    def _build_http_session(self) -> requests.Session:
        browser = self.session_config.browser
        if not browser:
            raise ExtractorError(
                "Saved requires an authenticated browser session. Configure DTIV_COOKIE_BROWSER."
            )
        try:
            from gallery_dl import cookies as gallery_cookies
            from gallery_dl import util as gallery_util

            cookies = gallery_cookies.load_cookies(
                (browser, None, None, None, ".instagram.com")
            )
            user_agent = gallery_util.USERAGENT_CHROME
            csrf = gallery_util.generate_token()
        except Exception as exc:
            raise ExtractorError(
                f"Could not read Instagram cookies from {browser}: {exc}\n\n"
                + self.session_config.auth_help()
            ) from exc

        http = requests.Session()
        cookie_values: dict[str, str] = {}
        for cookie in cookies:
            http.cookies.set(
                cookie.name,
                cookie.value,
                domain=cookie.domain,
                path=cookie.path or "/",
            )
            cookie_values[cookie.name] = cookie.value

        if not cookie_values.get("sessionid"):
            raise ExtractorError(
                "No Instagram sessionid cookie was found.\n\n" + self.session_config.auth_help()
            )

        # gallery-dl's current Instagram extractor intentionally refreshes the
        # csrftoken used for REST calls instead of relying on a stale browser value.
        self._csrf_token = csrf
        http.cookies.set("csrftoken", csrf, domain=".instagram.com", path="/")
        http.headers.update(
            {
                "Accept": "*/*",
                "User-Agent": user_agent,
                "Connection": "keep-alive",
                "Referer": self.ROOT + "/",
            }
        )
        return http

    def _request_headers(self, url: str) -> dict[str, str]:
        host = (urlparse(url).hostname or "").lower()
        return {
            "Accept": "*/*",
            "X-CSRFToken": self._csrf_token,
            "X-IG-App-ID": "936619743392459",
            "X-ASBD-ID": "129477",
            "X-IG-WWW-Claim": self._www_claim,
            "X-Requested-With": "XMLHttpRequest",
            "Connection": "keep-alive",
            "Referer": self.ROOT + "/",
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Site": "same-site" if host == "i.instagram.com" else "same-origin",
        }

    def _fetch_collections(self, http: requests.Session) -> list[RemoteInstagramCollection]:
        result: list[RemoteInstagramCollection] = []
        max_id: str | None = None
        seen: set[str] = set()
        endpoint: str | None = None

        while True:
            params = {
                "collection_types": json.dumps(["ALL_MEDIA_AUTO_COLLECTION", "MEDIA"]),
                "include_public_only": "0",
                "get_cover_media_lists": "true",
            }
            if max_id:
                params["max_id"] = max_id

            data, endpoint = self._request_json_fallback(
                http,
                self.COLLECTIONS_ENDPOINTS,
                params=params,
                resource="Instagram Collections",
                preferred=endpoint,
            )
            items = data.get("items") or data.get("collections") or []
            for item in items:
                if str(item.get("collection_type") or "").upper() == "ALL_MEDIA_AUTO_COLLECTION":
                    continue
                external_id = str(item.get("collection_id") or item.get("id") or "").strip()
                name = str(item.get("collection_name") or item.get("name") or "").strip()
                if not external_id or not name or external_id in seen:
                    continue
                seen.add(external_id)
                count = item.get("collection_media_count")
                try:
                    count = int(count) if count is not None else None
                except (TypeError, ValueError):
                    count = None
                result.append(RemoteInstagramCollection(external_id, name, count))

            next_id = data.get("next_max_id")
            if not data.get("more_available") or not next_id or next_id == max_id:
                break
            max_id = str(next_id)
            if self.request_pause:
                time.sleep(self.request_pause)
        return result

    def _fetch_saved_posts(
        self,
        http: requests.Session,
        *,
        max_posts: int | None,
        progress: Callable[[int, int], None] | None,
        start_cursor: str | None = None,
    ) -> tuple[list[RemoteSavedPost], bool, int, str | None]:
        posts: list[RemoteSavedPost] = []
        seen: set[str] = set()
        max_id: str | None = start_cursor
        pages = 0
        complete = True
        page_cap = 200
        endpoint: str | None = None

        while True:
            remaining = max_posts - len(posts) if max_posts is not None else 50
            params = {"count": str(max(1, min(50, remaining)))}
            if max_id:
                params["max_id"] = max_id

            data, endpoint = self._request_json_fallback(
                http,
                self.SAVED_ENDPOINTS,
                params=params,
                resource="Instagram Saved",
                preferred=endpoint,
            )
            pages += 1
            for wrapper in data.get("items") or []:
                media = wrapper.get("media") if isinstance(wrapper, dict) else None
                # Some private/mobile variants return media objects directly.
                if not isinstance(media, dict) and isinstance(wrapper, dict):
                    media = wrapper if ("code" in wrapper and "user" in wrapper) else None
                if not isinstance(media, dict):
                    continue
                post = self._parse_saved_media(media)
                if post is None or post.shortcode in seen:
                    continue
                seen.add(post.shortcode)
                posts.append(post)

            if progress:
                progress(len(posts), pages)

            next_id = data.get("next_max_id")
            more_available = bool(data.get("more_available") and next_id and next_id != max_id)
            if max_posts and len(posts) >= max_posts:
                complete = not more_available
                return posts[:max_posts], complete, pages, (str(next_id) if more_available else None)
            if not more_available:
                break
            if pages >= page_cap:
                complete = False
                return posts, complete, pages, str(next_id)
            max_id = str(next_id)
            if self.request_pause:
                time.sleep(self.request_pause)
        return posts, complete, pages, None

    @classmethod
    def _parse_saved_media(cls, media: dict) -> RemoteSavedPost | None:
        shortcode = str(media.get("code") or "").strip()
        user = media.get("user") or {}
        username = str(user.get("username") or "").strip()
        if not shortcode or not username:
            return None

        caption_obj = media.get("caption")
        caption = caption_obj.get("text") if isinstance(caption_obj, dict) else None
        carousel = media.get("carousel_media") or []
        items = carousel if isinstance(carousel, list) and carousel else [media]
        media_count = len(items)
        has_video = any(bool(item.get("video_versions")) for item in items if isinstance(item, dict))
        if media_count > 1:
            media_type = "carousel"
        elif has_video:
            media_type = "video"
        else:
            media_type = "image"

        remote_media: list[RemoteSavedMedia] = []
        for position, item in enumerate(items, start=1):
            if not isinstance(item, dict):
                continue
            item_has_video = bool(item.get("video_versions"))
            item_type = "video" if item_has_video else "image"
            item_preview = cls._preview_url(item)
            item_media_url = cls._video_url(item) if item_has_video else item_preview
            remote_media.append(
                RemoteSavedMedia(
                    position=position,
                    media_type=item_type,
                    preview_url=item_preview,
                    media_url=item_media_url,
                )
            )

        preview_url = remote_media[0].preview_url if remote_media else cls._preview_url(media)
        collection_ids = media.get("saved_collection_ids") or []
        if not isinstance(collection_ids, (list, tuple)):
            collection_ids = []
        collection_ids = tuple(str(value) for value in collection_ids if value is not None)

        timestamp = media.get("taken_at") or media.get("created_at")
        published_at = None
        try:
            if timestamp:
                published_at = datetime.fromtimestamp(int(timestamp), tz=timezone.utc)
        except (TypeError, ValueError, OSError):
            published_at = None

        is_reel = media_type == "video" and not carousel
        kind = "reel" if is_reel else "p"
        return RemoteSavedPost(
            shortcode=shortcode,
            username=username,
            permalink=f"https://www.instagram.com/{kind}/{shortcode}/",
            caption=str(caption) if caption else None,
            preview_url=preview_url,
            media_type=media_type,
            media_count=media_count,
            collection_ids=collection_ids,
            media_items=tuple(remote_media),
            published_at=published_at,
        )

    @staticmethod
    def _video_url(media: dict) -> str | None:
        versions = media.get("video_versions") or []
        if versions and isinstance(versions[0], dict):
            url = versions[0].get("url")
            if url:
                return str(url)
        return None

    @staticmethod
    def _preview_url(media: dict) -> str | None:
        candidates = ((media.get("image_versions2") or {}).get("candidates") or [])
        if candidates and isinstance(candidates[0], dict):
            url = candidates[0].get("url")
            if url:
                return str(url)
        carousel = media.get("carousel_media") or []
        if carousel and isinstance(carousel[0], dict):
            candidates = ((carousel[0].get("image_versions2") or {}).get("candidates") or [])
            if candidates and isinstance(candidates[0], dict) and candidates[0].get("url"):
                return str(candidates[0]["url"])
        return None

    @staticmethod
    def _placeholder_collections(posts: list[RemoteSavedPost]) -> list[RemoteInstagramCollection]:
        ids = sorted({cid for post in posts for cid in post.collection_ids if cid})
        return [RemoteInstagramCollection(cid, f"Collection {cid}", None) for cid in ids]

    def _request_json_fallback(
        self,
        http: requests.Session,
        urls: tuple[str, ...],
        *,
        params: dict | None,
        resource: str,
        preferred: str | None = None,
    ) -> tuple[dict, str]:
        ordered = list(urls)
        if preferred in ordered:
            ordered.remove(preferred)
            ordered.insert(0, preferred)

        failures: list[str] = []
        auth_failure = False
        rate_limited = False

        for url in ordered:
            try:
                response = http.get(
                    url,
                    timeout=45,
                    params=params,
                    headers=self._request_headers(url),
                    allow_redirects=True,
                )
            except requests.RequestException as exc:
                failures.append(f"{urlparse(url).netloc}: network error ({exc})")
                continue

            claim = response.headers.get("x-ig-set-www-claim")
            if claim:
                self._www_claim = claim
            csrf = response.cookies.get("csrftoken")
            if csrf:
                self._csrf_token = csrf

            if response.status_code in {401, 403}:
                auth_failure = True
                failures.append(f"{urlparse(url).netloc}: HTTP {response.status_code}")
                continue
            if response.status_code == 429:
                rate_limited = True
                failures.append(f"{urlparse(url).netloc}: HTTP 429")
                continue
            if not response.ok:
                failures.append(f"{urlparse(url).netloc}: HTTP {response.status_code}")
                continue

            try:
                data = response.json()
            except ValueError:
                failures.append(f"{urlparse(url).netloc}: non-JSON response")
                continue
            if not isinstance(data, dict):
                failures.append(f"{urlparse(url).netloc}: unexpected JSON payload")
                continue
            if data.get("status") == "fail":
                failures.append(
                    f"{urlparse(url).netloc}: {data.get('message') or 'status=fail'}"
                )
                continue
            return data, url

        if rate_limited:
            raise ExtractorError(
                f"{resource} hit Instagram rate limiting. Wait before syncing again."
            )
        if auth_failure and len(failures) == len(ordered):
            raise ExtractorError(
                f"Instagram rejected the authenticated session while loading {resource}. "
                "Log in again in Firefox and close Firefox before retrying."
            )

        detail = "; ".join(failures) or "no compatible endpoint responded"
        raise ExtractorError(
            f"{resource} could not be loaded using the compatible endpoint set. {detail}. "
            "The rest of DTIV remains usable; this connector can be updated independently."
        )
