# DTIV v0.2.0-test.3 — Discovery, Recovery & Release Hardening

Third consolidated five-adjustment test batch for DTIV 0.2.0.

## 1. Bonjour / mDNS Mobile Access discovery
- Desktop advertises `_dtiv._tcp.local.` while Mobile Access is running.
- Advertisement includes API version and desktop version metadata.
- Discovery failure does not stop the HTTP API; Diagnostics reports it separately.

## 2. Media Viewer refinement
- Added Fullscreen / Exit Fullscreen control.
- `F` toggles fullscreen.
- `Home` jumps to the first media item in the current post.
- `End` jumps to the last media item.

## 3. Queue recovery
- Queue Pause/Resume state persists in `settings.json`.
- Added Retry All Failed without duplicating Queue rows.
- Existing interrupted-job recovery remains active on startup.

## 4. Windows update hardening
- Installer stops only Python/pythonw processes launched from the DTIV install root.
- Old installed files are removed before copying the new build, preventing stale modules from surviving upgrades.
- `.venv` is preserved for faster updates.
- `%LOCALAPPDATA%\DataTech\DTIV` remains untouched.

## 5. Saved / Library sorting
- Saved: Newest indexed, Oldest indexed, Username A–Z.
- Library: Newest archived, Oldest archived, Username A–Z.
- Saved still queries only the active 50-item page from SQLite.

No database migration is required.
