# DTIV v0.1 Architecture

## Responsibility

DTIV captures, triages and preserves Instagram content. DTIA catalogs and explores the broader local visual archive.

## Core flow

```text
Instagram URL / Saved
        |
        v
Ingestion / Connectors
        |
        v
Extractor chain
 gallery-dl -> yt-dlp fallback
        |
        v
Download staging
        |
        v
Canonical naming
username_shortcode_XX.ext
        |
        v
Metadata + SHA-256
        |
        v
SQLite + sidecar metadata.json
        |
        v
Library
        |
        v
Future DTIA integration
```

## Architectural rules

1. Local-first; no mandatory server.
2. Instagram-facing logic lives behind connectors.
3. A Post is not a Media file: one post can own many media rows.
4. Instagram Collections and editable DTIV Collections are separate concepts.
5. Collections are virtual relationships, not duplicate physical files.
6. Every archived file keeps source username and provenance.
7. Queue/download operations must not block the Qt UI.
8. DTIV and DTIA never share one database.
