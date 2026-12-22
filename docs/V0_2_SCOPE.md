# DTIV v0.2.0 — Windows scope

## Pillar 1 — Mobile Access
- Local API and pairing/security.
- Saved, Collections, Library and Queue remote access.
- Queue and collection actions from future DTIV Mobile.
- Bonjour/mDNS discovery. **Implemented in test.3.**
- Preview/thumbnails and real-time Queue events. **Implemented in dev.3+ via API v1/WebSocket.**

## Pillar 2 — Explore -> Save to DTIV
- Authenticated Explore browsing. **Implemented in dev.2 (embedded persistent web profile).**
- Open post/Reel and Save to DTIV without downloading originals. **Implemented in dev.2.**
- Add to Queue / Download Now from Explore. **Implemented in dev.2.**

## Pillar 3 — Desktop experience
- Search/filter improvements. **Implemented across test.1–test.4, including DTIV Collection filters.**
- Unified Saved/Collections/Library Media Viewer with carousel/video support. **Implemented in dev.6.**
- Explicit checkbox-based Saved batch selection with Select All Visible / Invert / Clear. **Implemented in dev.7.**
- 50-item Saved sync checkpoints and local pagination. **Implemented in dev.4.**
- Explore process isolation from the main DTIV process. **Implemented in dev.5.**
- Queue diagnostics/status polish. **Implemented across test.1–test.3.**
- Windows packaging with official Desktop and Start Menu shortcuts, direct launch and clean uninstall behavior. **Implemented in test.2; update hardening in test.3.**

## Deferred to 0.2.x+
- Tags, notes and favorites.
- FTS5 full-text search.
- pHash visual deduplication.
- Multi-select overlays in Explore.
- Desktop-to-Desktop sync.
- DTIV Mobile itself (starts after v0.2.0 Windows stable).

## Release-readiness status after test.4
- Current implementation covers all planned v0.2.0 structural pillars.
- Remaining work is release-candidate regression, documentation normalization and final packaging validation.
- Full VRE entities/AI remain intentionally deferred; v0.2.0 is VRE-ready infrastructure only.
