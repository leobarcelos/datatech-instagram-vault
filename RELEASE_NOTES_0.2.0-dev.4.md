# DTIV 0.2.0-dev.4 — Windows

## Saved Pagination & Batch Foundation

This development build begins the VRE-ready restructuring of DTIV Saved without introducing the Visual Reference Engine itself.

### Changed
- Instagram Saved sync checkpoint size reduced from **200 to 50 posts**.
- Saved gallery page size reduced to **50 cards**.
- Local Saved pagination now shows the explicit total, current page and total page count.
- Added direct page navigation through a page-number control.
- Saved page rendering now queries only the current 50-row page from SQLite rather than materializing the full matching Saved set in memory.
- Persisted Instagram Saved cursor/checkpoint behavior is preserved for safe incremental continuation.

### Compatibility
- No database migration is required for this build.
- Existing Saved data, Instagram Collections, DTIV Collections, Library and Queue remain compatible.
- Mobile Access API v1 keeps its existing maximum page-size contract to avoid breaking the current iPadOS client prototype.

### Scope
This build intentionally does not yet include the unified Media Viewer, cache manager, VRE entities, AI classification, Multi-Account or the planned Explore process decoupling.
