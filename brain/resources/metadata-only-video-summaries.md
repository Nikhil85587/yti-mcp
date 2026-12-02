---
type: research
created: 2026-11-20
tags: [research, metadata]
source: "docs/srs/SRS.docx, section 4.8"
author: HanishPenumarti (AI-assisted setup)
requirements: [FR-8, CON-1]
---

# What evidence can a video summary use?

- The server returns metadata such as title, channel, publication date, duration, tags, counts and description. Chapter labels come from the description.
- Mark the payload as metadata-only. The AI client writes the summary and labels its basis for the reader.
- Use official API data. The project excludes downloading videos and scraping transcripts.

## Why it matters for YTI-MCP

FR-8 requires the summary to identify its evidence. When the description is sparse, the client has correspondingly little material to summarize.

Source: [Project SRS](../../docs/srs/SRS.docx), section 4.8. Tracking: [issue #15](https://github.com/Nikhil85587/yti-mcp/issues/15).

Related: [[project-statement]] · [[stage-1-requirements]]
