# DTIV 0.2.0-dev.5 — Windows

## Explore Isolation + Collection Preview

This development build isolates the Chromium-backed Explore browser from the main DTIV desktop process and adds Collection lightbox preview.

### Explore
- The main DTIV process no longer imports Qt WebEngine.
- Opening Explore starts a dedicated `DTIV Explore` process.
- The persistent Instagram web profile remains under DTIV Cache/WebEngine/Explore.
- Closing the Explore window ends that process and releases its browser memory.
- Save to DTIV, Add to Queue, Download Now and Open Original remain available in the isolated Explore window.
- The main Queue controller polls for jobs created by the Explore process so queued work is picked up automatically.

### Collections
- Double-click a Collection card to open the DTIV lightbox preview.
- Previous/Next and keyboard navigation traverse the currently selected Collection.
- Preview remains non-destructive: it does not download or archive the original.
- Full carousel navigation and inline video remain scheduled for the unified Media Viewer work.

### Compatibility
- Carries forward dev.4's validated 50-item Saved checkpoints and pagination.
- No database migration is required.
- Existing AppData, Saved index, Collections, Library and Queue are preserved.
