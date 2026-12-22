# DataTech Instagram Vault 0.2.0-dev.1

First development build of the DTIV 0.2.0 cycle for Windows.

## Mobile Access foundation

- Optional local-network Mobile Access server integrated with DTIV Desktop.
- Desktop remains the source of truth; the SQLite database is never shared directly.
- Mobile Access can be enabled/disabled from Settings.
- Local endpoint and port are shown in Settings.
- Single-use 6-digit pairing codes.
- Per-device bearer tokens are generated after pairing; only SHA-256 hashes are persisted by Desktop.
- Paired-device count and revoke-all control.
- API v1 endpoints for:
  - health/status;
  - pairing;
  - paired-device list;
  - Saved (up to 200 items per request);
  - DTIV Collections and collection contents;
  - Library;
  - Queue;
  - add URL to Queue;
  - add posts to a DTIV Collection.
- Mobile Access is local-network only in this preview and is intended to support the future DTIV Mobile app for iPad/iPhone.

## Not yet included in dev.1

- iPad/iPhone app itself.
- Bonjour/mDNS automatic discovery.
- WebSocket live Queue events.
- Thumbnail/preview streaming endpoints.
- Per-device revoke UI (dev.1 provides revoke all).
- Explore -> Save to DTIV.
- Windows installer/Desktop shortcut refresh.
- Search/filter and lightbox enhancements planned for 0.2.0.

## Compatibility

This is a development build. It uses the existing DTIV data directory and database without replacing or resetting the user's Library/Saved/Collections data.
