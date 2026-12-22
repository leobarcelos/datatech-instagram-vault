# DTIV 0.2.0-dev.3 — Windows

This build freezes **Mobile Access API v1** so DTIV Mobile for iPadOS can begin against a stable Desktop contract.

## Added / stabilized
- Versioned `/api/v1` contract.
- Stable pagination envelopes for Saved, Collection posts, Library and Queue.
- Saved remains capped at 200 items per page.
- Desktop-served JPEG thumbnails via `/posts/{post_id}/thumbnail`.
- Local Library filesystem paths are removed from Mobile DTOs.
- Queue WebSocket snapshots at `/api/v1/ws/queue` for real-time client updates.
- Add/remove Collection membership from Mobile.
- Capability advertisement in `/health`.
- Machine-readable authentication/media error codes.
- `docs/MOBILE_API_V1.md` is the contract for DTIV Mobile v0.1.

## Compatibility
No database migration is required. Existing DTIV 0.2.0-dev.2 data is preserved. Mobile Access remains disabled by default unless previously enabled in Settings.
