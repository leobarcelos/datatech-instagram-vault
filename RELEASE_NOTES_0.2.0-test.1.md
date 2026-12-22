# DTIV 0.2.0-test.1 — Storage, Search & Diagnostics Test Build

This consolidated test build closes the first five-adjustment roadmap batch after dev.7.

## 1. Storage / Cache Manager
- Settings now reports Thumbnail Cache, Temporary Cache and protected Reference Preview sizes.
- Clear Thumbnail Cache and Clear Temporary Cache are explicit, confirmed operations.
- Clean Orphaned Cache removes only regenerable zero-byte/temp artifacts.
- Saved, Collections, Library, metadata, database and Reference Previews are never removed by cache cleanup.

## 2. Logical Storage Volumes — VRE-ready
- DTIV now exposes a logical LOCAL_PRIMARY volume.
- An optional external archive volume can be registered without moving existing data.
- Volume availability is reported ONLINE/OFFLINE from its configured mount path.
- No automatic migration or destructive file move is performed in this build.

## 3. Queue Improvements
- Queue can be filtered by All, Active/Pending, Completed, Failed or Cancelled.
- Error code and error message are displayed together when available.
- Retry is made explicit for failed/cancelled jobs.

## 4. Search / Filters
- Saved adds database-backed search by username or shortcode plus media-type filtering.
- Existing Instagram Collection and archive-status filters remain compatible with pagination.
- Library adds search by username/shortcode and image/video/mixed filters.

## 5. Diagnostics
- Settings can run local diagnostics for Firefox discovery, gallery-dl, yt-dlp, FFmpeg, database, data-root writability and Mobile Access state.

## Preserved behavior
- Saved sync/checkpoints and local pages remain 50 items.
- Unified Media Viewer remains available.
- Explore remains isolated from the main process.
- Explicit checkbox batch selection remains available.
- No database migration is required for this five-adjustment batch.
