# DTIV Mobile Access API v1

**Status:** Frozen for DTIV Mobile v0.1 development  
**Desktop baseline:** DTIV 0.2.0-dev.3 (Windows)  
**Base path:** `/api/v1`

The Desktop is the source of truth. Mobile clients never open or synchronize `dtiv.sqlite` directly.

## Authentication

1. User enables Mobile Access in Desktop Settings.
2. Desktop generates a single-use six-digit pairing code.
3. Client calls `POST /api/v1/pair` with `code` and `device_name`.
4. Desktop returns a bearer token. Store it in iOS/iPadOS Keychain.
5. HTTP endpoints require `Authorization: Bearer <token>`.
6. Queue WebSocket uses `?token=<token>` in v1.
7. Revoking the device invalidates its token immediately.

## Discovery / health

`GET /api/v1/health` is unauthenticated and returns the API version, Desktop version and capabilities.

## Stable resources

- `POST /pair` — pair a device.
- `GET /devices` — paired device list.
- `GET /saved?offset=0&limit=200` — paginated Saved. Maximum page size: 200.
- `GET /collections` — DTIV Collections.
- `GET /collections/{id}/posts?offset=0&limit=200` — collection contents.
- `POST /collections/{id}/posts` — add post IDs.
- `DELETE /collections/{id}/posts` — remove post IDs.
- `GET /library?offset=0&limit=100` — paginated Library; filesystem paths are intentionally omitted.
- `GET /queue?offset=0&limit=100` — paginated Queue.
- `POST /queue` — enqueue a URL.
- `GET /posts/{post_id}/thumbnail` — JPEG preview served by Desktop.
- `WS /ws/queue?token=...` — sends `queue.snapshot` whenever Queue state changes.

## Pagination envelope

```json
{
  "items": [],
  "pagination": {
    "offset": 0,
    "limit": 200,
    "total": 6400,
    "has_more": true,
    "next_offset": 200
  }
}
```

## Saved DTO

Stable keys for Mobile v0.1 include: `post_id`, `username`, `shortcode`, `permalink`, `caption`, `preview_url`, `media_type`, `media_count`, `archived`, `status`, `collection_ids`, `from_instagram`, `from_dtiv`, `in_dtiv_collection`, `source_label`, `thumbnail_url`.

## Library DTO

Stable keys: `post_id`, `username`, `shortcode`, `permalink`, `caption`, `archived_at`, `media_count`, `media_types`, `thumbnail_url`. Local Windows paths are intentionally not part of the Mobile contract.

## Errors

Authentication and media errors use an HTTP status plus a machine-readable `detail.code` and human-readable `detail.message`. Clients must branch on the code, not the English message.

## Compatibility rule

Fields may be added to API v1 responses, but existing documented fields and meanings must not be removed or changed while DTIV Mobile v0.x consumes API v1. Breaking changes require `/api/v2`.
