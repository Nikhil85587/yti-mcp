---
type: research
created: 2026-11-20
tags: [research, similar]
source: "docs/srs/SRS.docx, section 4.2"
author: HanishPenumarti (AI-assisted setup)
requirements: [FR-2, CON-3]
---

# How do we compare channels?

- Resolve the submitted URL, handle or channel ID before building a profile.
- Combine the channel description, keywords and topics with titles from up to 50 recent uploads. Gather candidates from channel search and the creators of videos similar to the seed uploads.
- Rank by profile text similarity, topics, primary category and upload-length profile. Exclude the seed and channels with no public uploads.

## Why it matters for YTI-MCP

FR-2 calls for an explanation with each result. Two channels covering the same topic can differ in the length of material they publish.

Source: [Project SRS](../../docs/srs/SRS.docx), section 4.2. Tracking: [issue #9](https://github.com/Nikhil85587/yti-mcp/issues/9).

Related: [[similar-video-ranking]] · [[stage-1-requirements]]
