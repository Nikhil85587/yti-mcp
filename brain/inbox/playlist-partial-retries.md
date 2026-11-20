---
type: research
created: 2026-11-20
tags: [research, playlist]
source: "docs/srs/SRS.docx, section 4.5"
author: HanishPenumarti (AI-assisted setup)
requirements: [FR-5.8, FR-5.9]
---

# How should a partially created playlist be retried?

- After confirmation, create the playlist once and insert its videos in proposal order.
- Return the playlist URL on success. If an item insert fails, report which videos were added.
- Retry remaining items in the existing playlist. For example, if two of three items succeeded, the retry should add the missing item to that same playlist.

## Why it matters for YTI-MCP

FR-5.9 gives an observable recovery criterion: one playlist, with successful inserts preserved across the retry.

Source: [Project SRS](../../docs/srs/SRS.docx), section 4.5. Tracking: [issue #12](https://github.com/Nikhil85587/yti-mcp/issues/12).

Related: [[playlist-write-confirmation]] · [[stage-1-requirements]]
