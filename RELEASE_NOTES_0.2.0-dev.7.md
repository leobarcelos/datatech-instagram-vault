# DTIV 0.2.0-dev.7 — Explicit Batch Selection

This development build makes Saved batch actions explicit and predictable.

## New
- Checkbox on every Saved card.
- Live selected-item counter.
- Select All Visible.
- Invert Selection.
- Clear Selection.
- Neon-red border on checked cards.

## Batch actions
The following actions now operate only on checked cards:
- Add to Collection…
- Download To…
- Download Selected

`Download Selected` continues to add the chosen references to DTIV's persistent download Queue; it does not bypass Queue processing.

Selection is intentionally page-local, matching the 50-item Saved pagination model. Changing page or filters starts a fresh visible selection.

## Compatibility
- No database migration.
- No changes to Saved sync data.
- Unified Media Viewer, isolated Explore, carousel metadata and Mobile Access API v1 are preserved.
