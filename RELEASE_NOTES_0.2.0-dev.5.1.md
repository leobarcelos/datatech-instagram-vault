# DTIV 0.2.0-dev.5.1 — Windows

Hotfix for Collection lightbox preview.

## Fixed
- Double-clicking a Collection item can now reuse the thumbnail already cached by Saved.
- The preview resolves `Thumbnails/collections` first, then `Thumbnails/saved`, then an archived local image when available.
- The misleading requirement to return to Saved is avoided for Collection items whose thumbnail is already present there.

No database migration is required.
