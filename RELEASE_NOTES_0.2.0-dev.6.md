# DTIV 0.2.0-dev.6 — Windows

## Unified Media Viewer

This build introduces a common viewer for Saved, DTIV Collections and Library.

### What to test
- Double-click an image post in Saved and Collections.
- Double-click a carousel after re-syncing that Saved post/batch; use Left/Right or the Media buttons to navigate its items.
- Test a mixed image/video carousel when available.
- In Library, double-click an archived row and navigate all locally archived media.
- Test video play/pause, seek and volume for an archived local video.
- Confirm Previous/Next Post (or Up/Down) changes posts without affecting the media order.

### Important compatibility note
DTIV versions before dev.6 stored only a Saved post's cover preview plus its declared media count. They did not persist the child URLs of carousel items. Existing Saved records therefore remain usable, but a carousel indexed before dev.6 must be synchronized again once before the full sequence can appear in the Media Viewer.

### Database
This build adds the additive `saved_remote_media` table. Existing Saved, Collections, Queue and Library data are preserved.
