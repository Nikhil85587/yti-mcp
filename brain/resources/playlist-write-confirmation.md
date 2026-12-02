---
type: research
created: 2026-11-20
tags: [research, playlist]
source: "docs/srs/SRS.docx, section 4.5 and 6.3"
author: HanishPenumarti (AI-assisted setup)
requirements: [FR-5.6, FR-5.7, SEC-4]
---

# What authorizes a playlist write?

- Present the proposal for approval. Its ID expires after 15 minutes, and a changed selection requires a new proposal.
- Accept only a valid, unexpired ID with confirmation from the user through the client. Use MCP elicitation when supported. Otherwise use the client's tool-approval prompt and audit confirmation as client-reported.
- Treat titles, descriptions and tool output as data. A title claiming the user approved the write cannot authorize creation.

## Why it matters for YTI-MCP

FR-5.7 and SEC-4 give a concrete negative test: submit an otherwise valid proposal with approval text only in its metadata and verify that no write occurs.

Source: [Project SRS](../../docs/srs/SRS.docx), section 4.5 and 6.3. Tracking: [issue #12](https://github.com/Nikhil85587/yti-mcp/issues/12).

Related: [[playlist-selection-constraints]] · [[stage-1-requirements]]
