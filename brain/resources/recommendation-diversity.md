---
type: research
created: 2026-11-20
tags: [research, recommendation]
source: "docs/srs/SRS.docx, section 4.3"
author: HanishPenumarti (AI-assisted setup)
requirements: [FR-3, CON-3]
---

# How does personalization avoid repeating a user's library?

- Build the interest profile from liked videos, subscriptions and the user's playlists using read-only access. Watch history is unavailable.
- Generate candidates from profile terms and categories and recent uploads of up to 25 subscribed channels in API relevance order. Remove videos already liked or saved.
- Limit each channel to one third of the list, rounded up. For ten results the cap is four. Disclose any relaxation due to too few candidates and explain each recommendation.

## Why it matters for YTI-MCP

FR-3 gives testers two separate checks: whether the results are new to the user and whether one channel dominates the list.

Source: [Project SRS](../../docs/srs/SRS.docx), section 4.3. Tracking: [issue #10](https://github.com/Nikhil85587/yti-mcp/issues/10).

Related: [[similar-video-ranking]] · [[stage-1-requirements]]
