# Changelog

## 0.1.0 Patch 2 — Library stale-entry cleanup

- Library now reconciles its database state with the physical archive on refresh/open.
- If every recorded media file for an archived post has been moved or removed externally, DTIV removes the stale Library and MediaItem records and marks the post as not archived.
- Saved references and DTIV Collection membership are preserved, allowing the post to be downloaded again later.
- Added **Refresh / Clean Missing** to Library for immediate manual reconciliation after moving files in Explorer.
- DTIV never deletes or moves physical files during this cleanup; it only removes stale database references.
- Partially present carousels are retained when at least one recorded media file still exists.
- No database migration is required.

## 0.1.0 Patch 1 — Saved collection fade

- Saved posts that already belong to at least one DTIV Collection now appear visually faded in the Saved gallery.
- The thumbnail is rendered at reduced opacity while the post remains selectable and actionable.
- The existing neon-red selection border remains visible when a faded post is selected.
- Saved refreshes immediately after Add to Collection, so the new visual state appears without restarting DTIV.
- No database migration is required and existing AppData/Library data is preserved.

## 0.1.0 — Stable

First stable DataTech Instagram Vault release, promoted from the validated dev.15 codebase.

### Release highlights
- Authenticated Instagram downloader for images, video, Reels and carousels.
- Persistent Saved index with 200-post incremental sync and Instagram Collection reconstruction.
- Local DTIV Saved references with later download through Queue.
- Visual DTIV Collections with thumbnail selection and direct Queue actions.
- Persistent Queue, Library, metadata/provenance, SHA-256 and `metadata.json` sidecars.
- Configurable download destinations while retaining DTIV tracking.
- Image/video thumbnails with FFmpeg fallback.
- Final light-gray / black / neon-red visual system and About/credits page.
- Added clean-start utility `reset_dtiv_data.bat` for removing development/test AppData before regular use.

### Validation
- Promoted after the complete dev.15 functional validation cycle.
- **51 automated regression tests passed on the release codebase.**

## 0.1.0-dev.15

Visual Collections workflow and About surface cleanup.

### Added
- Collection members are now displayed as **visual thumbnail cards**, matching the Saved browsing model.
- Collection cards support multi-selection with the same **3 px neon-red selection frame** used in Saved.
- **Add to Queue** directly from a selected DTIV Collection.
- **Download To…** directly from a selected DTIV Collection for an ad-hoc destination folder.
- Collection summary now reports total posts, pending downloads and archived items.
- Remote Saved thumbnails are reused when already cached; archived local media can generate thumbnails through the existing ThumbnailService/FFmpeg pipeline.

### Changed / fixed
- Collections continue to show **only actual members** of the selected Collection, but no longer as a text-only table.
- Already archived Collection items are skipped when queuing downloads, preserving the v0.1 single-archive rule.
- The About hero/card is now visually **fully white**, including nested icon/text panels; the gray patch visible in dev.14 was removed.

### Tests
- Added Collection visual/queue metadata coverage.
- Added regression coverage for the neon-red Collection selection frame.
- Added regression coverage for the fully white About hero.
- **51 automated tests passing.**

## 0.1.0-dev.14

About/credits and corrected Collection membership view.

### Added
- **About** page in the main navigation.
- Product/version information, DTIV tagline and local-first description.
- Credits for **Leo Barcelos** for idealization, concept, product direction and requirements.
- DataTech Computing Solutions project credit and OpenAI ChatGPT development support credit.
- Clickable GitHub button for `https://github.com/leobarcelos`.

### Fixed / changed
- Collections no longer display every known Saved/Library post with a Yes/No membership column.
- Selecting a DTIV Collection now shows **only the posts actually assigned to that Collection**.
- Membership additions remain centralized in **Saved → Add to Collection…**.
- Collections keeps **Remove Selected** for removing membership without deleting Saved references or Library files.

### Tests
- Added regression coverage proving Collection views return members only.
- Added About navigation/GitHub regression coverage.
- **48 automated tests passing.**

## 0.1.0-dev.13

First official DTIV visual system.

### Visual identity
- Light-gray application background with black high-contrast typography.
- White cards/surfaces and a slightly darker neutral-gray sidebar.
- Neon-red `#FF1744` as the single primary accent for selection, focus and key actions.
- Saved cards receive a **3 px neon-red border** when selected.
- Native Windows typography: Segoe UI Variable / Segoe UI, with no bundled font files.
- Custom DTIV outline-camera product mark inspired by photography/Instagram interaction without copying the official Instagram app icon.
- Rounded UI language: 8 px controls, 11 px media cards and 12 px preview surfaces.
- Primary, accent-outline and destructive button roles standardized across the interface.
- Sidebar active page uses a white surface plus neon-red left rule.
- Tables and secondary selections use a soft red tint while preserving black text.

### Architecture
- Centralized color/type/shape tokens in `presentation/style.py`.
- Added reusable programmatic camera icon in `presentation/icons.py`.
- Added `assets/dtiv-camera.svg` and `docs/DESIGN_SYSTEM.md`.
- All functional behavior from dev.12 is preserved.

### Tests
- Added visual-token regression tests for accent color, Saved selection frame and font stack.
- **45 automated tests passing.**

## 0.1.0-dev.12

Saved-to-Collection workflow and configurable download destinations.

### Added
- **Add to Collection…** directly in Saved. Selected remote references can be organized into a local DTIV Collection before their original media is downloaded.
- Collections now organize both Saved references and archived Library posts; a remote Saved reference does not need to be downloaded first.
- **Download To…** in Saved for an ad-hoc destination folder.
- Downloader destination module with **Choose Folder…** and **Use Default** controls.
- Configurable **default download destination** in Settings, persisted in `%LOCALAPPDATA%\\DataTech\\DTIV\\settings.json`.
- Per-Queue-job destination persistence so a queued download keeps its chosen folder even after restart or later Settings changes.
- Queue destination column.
- Alembic revision `0004` for `download_jobs.destination_root` plus a dev-build additive compatibility migration for existing databases.
- Sidecar metadata records the physical `storage_root` used for each archive.

### Behavior
- The built-in DTIV Library remains the default destination.
- A custom destination keeps the same `username/shortcode` folder structure, canonical filenames, metadata sidecar, hashes, provenance, SQLite registration and Library visibility.
- Changing the default destination affects future downloads only; existing Library records keep their actual paths.
- An already archived post is not implicitly duplicated into a second destination in v0.1.

### Tests
- Added configurable destination persistence coverage.
- Added Queue destination persistence/forwarding coverage.
- Added custom-root archive coverage.
- Added Saved-reference-to-DTIV-Collection coverage.
- **42 automated tests passing.**

## 0.1.0-dev.11

Local Saved references and 200-item incremental Saved workflow.

### Added
- **Save Reference** in Downloader: after a successful Analyze, a post can be stored in DTIV Saved without downloading its original media.
- Local references preserve username, shortcode, permalink, caption, preview URL when available, media type/count and first-seen timestamps.
- Saved provenance distinguishes references originating from Instagram, DTIV, or both.
- DTIV Saved references can later be selected and downloaded through the existing persistent Queue into Library.
- Incremental Instagram Saved synchronization in **batches of 200**.
- Persisted Saved pagination cursor: **Load Next 200 from Instagram** continues where the previous batch ended instead of scanning from the beginning.
- Visual Saved pagination also shows at most **200 cards at a time**, with Previous 200 / Next 200 controls.
- `saved_sources` and `saved_sync_state` persistence tables plus Alembic revision `0003`.
- Normalized extractor metadata now carries preview URL, media type and media count for Save Reference.

### Changed
- Replaced the old `Full Sync` UI with controlled `Sync First 200` / `Load Next 200 from Instagram` flow to reduce load on Instagram and the UI.
- Incremental batches never mark older Saved items as removed simply because the last batch reached the end of the feed.
- Existing dev.9/dev.10 Saved rows remain compatible and are treated as Instagram-originated until provenance is materialized.

### Tests
- Added local Save Reference persistence coverage.
- Added provenance merge coverage for items saved both on Instagram and in DTIV.
- Added incremental cursor continuation and final-batch regression coverage.
- Added preview/media-shape metadata coverage for gallery-dl and yt-dlp.
- **38 automated tests passing.**
