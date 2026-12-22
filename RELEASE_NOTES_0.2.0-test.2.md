# DTIV 0.2.0-test.2 — Windows Integration & Workflow Polish

This is the second consolidated five-adjustment validation build for DTIV 0.2.0.

## 1. Conventional Windows installation
- `install_dtiv.ps1` installs DTIV per-user under `%LOCALAPPDATA%\Programs\DataTech\DTIV`.
- Creates Desktop and Start Menu shortcuts.
- Uses the official DTIV camera icon.
- The shortcut launches through `pythonw`, so normal use does not open a terminal window.
- Installation path and version are registered under `HKCU\Software\DataTech\DTIV`.

## 2. Safe uninstall
- `uninstall_dtiv.ps1` removes application files, shortcuts and install registry metadata.
- DTIV user data under `%LOCALAPPDATA%\DataTech\DTIV` is preserved by default.
- Database, Saved index, Library metadata, settings, thumbnails and backups are therefore not silently destroyed by uninstall.

## 3. Queue Pause / Resume
- Queue can be paused globally.
- Pausing does not forcibly suspend an extractor in the middle of a file write.
- If a job is already running, it may finish; the next queued job will wait until Resume Queue.
- Queue summary visibly indicates the paused state.

## 4. Collections filters
- DTIV Collections can now be filtered by username/shortcode.
- Added All / Image / Video-Reel / Carousel media filtering.
- Added All / Saved only / Archived only state filtering.
- Double-click Media Viewer behavior remains available on the filtered result set.

## 5. Exportable diagnostics
- Settings can export a plain-text diagnostic report.
- Report includes DTIV version, timestamp, OS, Python, Firefox discovery, gallery-dl, yt-dlp, FFmpeg, database path/status, data-root writability and Mobile Access state.
- No credentials, Instagram passwords or session cookies are exported.

## Preserved
- 50-item Saved sync and pagination.
- Unified Media Viewer.
- Isolated Explore process.
- Explicit Saved batch selection.
- Storage / Cache Manager and logical Storage Volumes.
- No database migration is required for this build.
