---
type: research
created: 2026-11-20
tags: [research, incremental]
source: "docs/srs/SRS.docx, section 2.5 and 4.6"
author: HanishPenumarti (AI-assisted setup)
requirements: [FR-6, CON-5, CON-7, SEC-1]
---

# When does YTI-MCP need permission to manage a playlist?

- Use the installed-app OAuth flow with PKCE and a loopback redirect. Request youtube.readonly for personal read features and the youtube manage scope only when creating a playlist.
- Check sign-in, granted scopes and channel status. Explain when a signed-in account has no YouTube channel and cannot create a playlist.
- Refresh access tokens automatically. An expired or revoked refresh token requires reauthorization instructions.

## Why it matters for YTI-MCP

CON-7 and SEC-1 let reviewers test that exploring recommendations never causes a request for playlist-management permission.

Source: [Project SRS](../../docs/srs/SRS.docx), section 2.5 and 4.6. Tracking: [issue #13](https://github.com/Nikhil85587/yti-mcp/issues/13).

Related: [[playlist-write-confirmation]] · [[stage-1-requirements]]
