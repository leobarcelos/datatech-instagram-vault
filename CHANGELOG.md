# Changelog

## 0.2.0-test.4 — Collection Filtering, Device Control & Release Readiness

- Added DTIV Collection filtering to Saved and Library.
- Added per-device Mobile Access visibility and individual revocation.
- Updated current institutional credits to DataTech Labs.
- Added formal v0.2.0 release-candidate checklist and scope completion notes.
- No database migration required.


## 0.2.0-test.3 — Discovery, Recovery & Release Hardening

- Added Bonjour/mDNS advertisement for Mobile Access (`_dtiv._tcp.local.`), while keeping the API usable if discovery is unavailable.
- Added Media Viewer fullscreen mode (`F`), plus Home/End shortcuts for first/last media in a carousel.
- Queue pause state now persists across DTIV restarts, and **Retry All Failed** can requeue failed jobs in one action.
- Hardened Windows in-place updates: the installer stops only DTIV Python processes from the registered install folder and removes stale installed files while preserving the virtual environment and all user data.
- Added Saved and Library sort controls (newest/oldest/username) while preserving Saved's 50-item SQLite pagination.
- Updated Mobile Access diagnostics to expose Bonjour discovery state separately from API health.
- No database migration is required.

## 0.2.0-test.2 — Windows Integration & Workflow Polish

- Added a conventional per-user Windows installer under `%LOCALAPPDATA%\Programs\DataTech\DTIV`.
- Added Desktop and Start Menu shortcuts using the official DTIV icon and a hidden `pythonw` launcher.
- Registered the install path/version under `HKCU\Software\DataTech\DTIV`.
- Added a clean uninstaller that removes application files/shortcuts while preserving `%LOCALAPPDATA%\DataTech\DTIV` user data by default.
- Added global Queue Pause/Resume; an active job may finish, but no next job starts while paused.
- Added Collections search by username/shortcode plus media-type and Saved/Archived filters.
- Added exportable diagnostic reports with version, OS, Python, extractors, FFmpeg, database, paths and Mobile Access state.
- Updated Dashboard / What’s New for the consolidated second five-adjustment test batch.

## 0.2.0-test.1 — Storage, Search & Diagnostics Test Build

- Added Storage / Cache Manager with protected Reference Previews.
- Added logical primary/external Storage Volumes with online/offline status.
- Added Queue status filtering and clearer error/retry presentation.
- Added Saved username/shortcode + media-type search and Library search/type filters.
- Added runtime Diagnostics for Firefox, gallery-dl, yt-dlp, FFmpeg, database, paths and Mobile Access.
- Consolidates five roadmap adjustments into one validation build.

## 0.2.0-dev.7 — Explicit Batch Selection

### New
- Added an explicit checkbox to every Saved card for unambiguous batch selection.
- Added a live selected-item counter.
- Added **Invert Selection** alongside **Select All Visible** and **Clear Selection**.
- Checked cards receive the DTIV neon-red border independently from Qt's native selection model.

### Changed
- Saved batch actions now use checked cards as their source of truth.
- **Add to Collection**, **Download To** and **Download Selected** operate only on explicitly checked items.
- Batch selection is page-local, matching the 50-item Saved pagination model.

### Preserved
- No database migration is required.
- Unified Media Viewer, isolated Explore, Saved carousel-child metadata and 50-item sync/pagination are unchanged.


## 0.2.0-dev.6 — Unified Media Viewer

### New
- Replaced the Saved-only lightbox with a unified **Media Viewer** shared by Saved, Collections and Library.
- Added per-post carousel navigation with explicit `x / y` media counters.
- Added Previous/Next Post navigation while keeping Left/Right dedicated to media inside the current post.
- Added inline video playback with play/pause, seek and volume controls for local files and compatible remote video URLs.
- Double-clicking Library rows now opens the Media Viewer instead of opening the archive folder directly.

### Saved metadata foundation
- Added `saved_remote_media` to preserve the position, type, preview URL and remote media URL of each Saved carousel item.
- Instagram Saved sync now stores individual carousel children instead of discarding everything except the cover preview.
- Archived local media is preferred over remote URLs whenever both are available.
- Existing Saved posts remain valid; previously indexed carousels need one re-sync before their full child sequence becomes available to the viewer.

### Preserved
- Explore remains isolated from the main process.
- Saved synchronization and gallery pagination remain capped at 50 items per batch/page.
- Viewing media remains non-destructive and never archives a remote post automatically.


## 0.2.0-dev.5.1 — Collection Preview Cache Hotfix

- Fixed Collection double-click preview when the visible thumbnail comes from the Saved thumbnail cache.
- Collection Preview now resolves both Collection and Saved thumbnail caches before falling back to local archived media.
- No database migration or data changes.

## 0.2.0-dev.5 — Explore Isolation + Collection Preview

### Changed
- Decoupled **Explore** from the main DTIV process.
- Qt WebEngine / Chromium is now imported only by the dedicated `dtiv.explore_main` process.
- Selecting Explore launches the isolated browser process; closing its window releases Chromium memory without closing DTIV.
- Added lightweight external-queue polling so jobs queued from isolated Explore are picked up by the main Queue controller.
- Added double-click lightbox preview to **Collections**, reusing the existing DTIV preview surface.
- Collection preview can use cached Collection thumbnails and local archived image files when available.

### Preserved
- Carries forward the validated 50-item Saved sync/checkpoint and local pagination behavior from dev.4.
- No database migration is required.

## 0.2.0-dev.4 — Saved Pagination & Batch Foundation

### Changed
- Reduced Instagram Saved sync checkpoints from **200 to 50 posts**.
- Replaced 200-card Saved pages with **50-item pagination** showing range, total and page count.
- Added direct page-number navigation.
- Saved now queries only the current local page from SQLite instead of loading every matching Saved row before slicing.
- Preserved persisted Saved sync cursor/checkpoint semantics.
- Kept Mobile Access API v1 page-size compatibility for the existing mobile prototype.

### VRE readiness
- Establishes the 50-item batch/page convention approved for the future Visual Reference Engine pilot.
- No VRE entities or AI features are introduced in this build.

## 0.2.0-dev.3 — Explore → Save to DTIV

- Added **Explore** as a first-class page in the desktop sidebar.
- Added an embedded persistent Instagram browser based on Qt WebEngine.
- DTIV keeps its Explore web session under the local Cache/WebEngine directory, so the user can sign in once and reuse the session.
- Detects canonical Instagram `/p/`, `/reel/` and legacy `/tv/` post URLs while browsing.
- Added **Save to DTIV** from the currently open post/Reel; metadata is resolved through the existing authenticated extractor chain and stored as a Saved reference without downloading the original.
- Added **Add to Queue**, **Download Now** and **Open Original** actions from Explore.
- DTIV actions stay disabled on generic Explore/profile pages to avoid accidental references.
- Preserves all Mobile Access functionality introduced in dev.1.

## 0.1.1 — Saved lightbox preview + in-app version history

- Added a large lightbox-style preview for Saved posts.
- Double-clicking a Saved card opens the preview without changing single-click selection behavior.
- Previous/Next controls navigate the currently visible Saved page.
- Left/Right keyboard arrows navigate; Esc closes the preview.
- Open Original launches the Instagram permalink from the lightbox.
- The lightbox uses DTIV's cached Saved preview and does not archive/download the original into the Library.
- Carries forward the 0.1.0 Patch 1 collection fade and Patch 2 Library stale-entry cleanup.
- DTIV Mobile Companion remains roadmap-only and is not part of this desktop release.
- Dashboard now includes **What's New** for the current release plus a concise in-app version history covering v0.1.0, Patch 1, Patch 2 and v0.1.1.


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

## 0.2.0-dev.1 — Mobile Access foundation

- Added optional DTIV Mobile Access server for the Windows Desktop app.
- Added Settings controls for enable/disable, endpoint, port, pairing code and authorized-device reset.
- Added token-based local API for Saved, Collections, Library and Queue.
- Added remote Queue enqueue and Collection assignment actions.
- Kept Desktop as the single source of truth; no SQLite file sync is exposed.
- Prepared the protocol boundary for the future DTIV Mobile iPad/iPhone client.
