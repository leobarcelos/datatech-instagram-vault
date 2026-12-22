# DataTech Instagram Vault (DTIV)



Current test build: \*\*0.2.0-test.4 (pre-release)\*\*.



Latest stable GitHub release: \*\*0.1.0\*\*.What is new in 0.1.1

* Saved lightbox preview: double-click a Saved card to inspect its cached image at a much larger size.
* Navigate the current Saved page with Previous/Next buttons or the Left/Right arrow keys.
* Press Esc to close the preview and use Open Original to jump to Instagram.
* Includes the Saved collection fade and Library stale-entry cleanup from the 0.1.0 hotfixes.



DTIV is a local-first Instagram download, triage and preservation application for the DataTech ecosystem.

## Test build — v0.2.0-test.4

DTIV 0.2.0-test.4 is the fourth five-adjustment validation batch. It adds DTIV Collection filters to Saved and Library, per-device Mobile Access revocation, DataTech Labs institutional cleanup, and formal release-candidate readiness documentation. It preserves all functionality validated through test.3.

### Windows installation

For the conventional per-user install, right-click `install\_dtiv.ps1` and run it with PowerShell. DTIV is installed under `%LOCALAPPDATA%\\Programs\\DataTech\\DTIV`, with Desktop and Start Menu shortcuts. User data remains separate under `%LOCALAPPDATA%\\DataTech\\DTIV`.

For portable/development testing, `run\_dtiv.bat` remains available.



## What currently works

* Authenticated Instagram analysis/download using the Firefox browser session.
* Images, videos, Reels and carousels.
* Persistent download Queue with retry/cancel/recovery and per-job destination folders.
* Queue pause state persists across restarts, with bulk **Retry All Failed** recovery.
* Local Library with metadata/provenance.
* `username\_shortcode\_XX.ext` output naming.
* Image thumbnails and video/Reel thumbnails through FFmpeg.
* Editable local **DTIV Collections** for both Saved references and archived posts, with thumbnail cards, direct Queue actions and unified Media Viewer access.
* **Add to Collection…** directly from the Saved gallery, before downloading originals.
* **Instagram Saved indexing** without downloading originals first.
* Instagram Saved Collections reconstructed locally from Saved metadata.
* Remote/cached thumbnails for Saved posts.
* Unified **Media Viewer** for Saved, Collections and Library, with carousel `x / y` navigation and inline video playback when available.
* Media Viewer fullscreen mode with `F`, plus Home/End shortcuts inside carousels.
* Saved filters: All, Not downloaded and Archived.
* Explicit checkbox-based Saved batch selection with **Select All Visible**, **Invert Selection**, **Clear Selection** and **Download Selected** into the persistent Queue.
* **Save Reference**: keep an analyzed Instagram post in DTIV Saved without downloading the original media.
* Download a DTIV Saved reference later through the same Queue/Library pipeline.
* Instagram Saved synchronization in persistent **50-post checkpoints**.
* Saved gallery pagination capped at **50 visible cards per page**, with explicit total and page count.
* Configurable download destination: built-in Library by default, custom default in Settings, or ad-hoc **Download To…**.
* Resilient Saved connector with compatible endpoint fallbacks and non-fatal Collection discovery.

## Visual system

The first official DTIV interface uses a light-gray editorial base, black typography and neon-red `#FF1744` as the interaction accent. Saved cards receive a neon-red frame when selected. The sidebar is a slightly darker neutral gray, surfaces are white, and the product mark is a custom outline camera.

Typography uses **Segoe UI Variable / Segoe UI** on Windows, so the project ships no font files. The full token/reference sheet lives in `docs/DESIGN\_SYSTEM.md`.

## Run on Windows

Extract the ZIP and double-click:

`run\_dtiv.bat`

The first run creates `.venv` and installs the project dependencies automatically.

For authenticated Instagram access, keep your Instagram session available in Firefox. Closing Firefox before analysis/sync avoids cookie database locking issues.

## Local data

DTIV stores persistent data under:

`%LOCALAPPDATA%\\DataTech\\DTIV`

The application source folder can therefore be replaced by a newer release without losing the Library database, Saved index or downloaded media.



## Clean start after development testing

If you used the development builds and want to begin with a completely fresh DTIV database and default Library, close DTIV and run:

`reset\_dtiv\_data.bat`

The script requires explicit confirmation and removes only `%LOCALAPPDATA%\\DataTech\\DTIV` (database, default Library, Saved index, thumbnails, cache, logs, backups and local settings). It does **not** delete media previously downloaded to custom external destination folders.

After the reset, launch `run\_dtiv.bat`; DTIV recreates a clean data structure automatically.

## Save Reference

In **Downloader**:

1. Paste an Instagram post/Reel URL.
2. Click **Analyze**.
3. Click **Save Reference**.

DTIV stores the reference, metadata and thumbnail URL in **Saved** but does **not** download the original image/video. Later, select that item in Saved and click **Download Selected** to send it through Queue and archive it in Library.

## Instagram Saved — checkpoints and pages of 50

Open **Saved** and use:

* **Sync First 50** — starts/restarts the remote Saved index from the newest posts.
* **Sync Next 50** — continues from the cursor saved after the previous batch.

Each batch is persisted in SQLite. DTIV does not rescan the first 50 merely to load the next 50.

The gallery itself also renders at most 50 matching cards at once. Use the numbered pagination controls to navigate a large local index without creating thousands of UI cards simultaneously.

The Saved connector is isolated from DTIV Core because it relies on Instagram's authenticated internal web endpoints. If Instagram changes those endpoints, the existing Saved index, Queue, Library and local DTIV references remain usable.

## Collections

There are two different collection concepts:

* **Instagram Collections**: read-only structure reconstructed from Instagram Saved data.
* **DTIV Collections**: local, fully editable organizational structures.

Changing a DTIV Collection does not alter Instagram.

## Download destinations

The built-in DTIV Library remains the default archive root. You can:

* set another default folder in **Settings**;
* choose a one-off folder in **Downloader → Choose Folder…**;
* choose a one-off folder for selected Saved posts with **Download To…**.

DTIV keeps the `username/shortcode` folder structure, filename convention, `metadata.json`, hashes and SQLite provenance regardless of the physical destination. Queue jobs persist their chosen destination. Existing archived posts are not silently duplicated to a second folder in v0.1.

## Saved → DTIV Collection

Select one or more cards in **Saved** and click **Add to Collection…**. You can choose an existing local DTIV Collection or create a new one. The original media does not need to be downloaded first; Collections organize known DTIV references as well as archived Library items.



## About \& credits

The application includes an **About** page with DTIV version information, project credits and a direct link to Leo's GitHub profile (`@leobarcelos`).

## Collections behavior

The Collections page shows **only posts assigned to the selected DTIV Collection**. Members are displayed as thumbnail cards, can be multi-selected with the same neon-red frame used in Saved, and pending items can be sent directly to **Add to Queue** or **Download To…**. New assignments are made from **Saved → Add to Collection…**. Removing a post from a Collection never deletes the Saved reference or archived media.

## v0.1.1

* Saved lightbox preview.
* Dashboard Version History with What's New and public release highlights.



## Mobile Access API

DTIV 0.2.0-dev.3 froze Mobile Access API v1 for the iPadOS client; test.3 adds Bonjour/mDNS service discovery while preserving the same API contract. See `docs/MOBILE\_API\_V1.md`.

