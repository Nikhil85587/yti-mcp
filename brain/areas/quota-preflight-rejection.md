---
type: research
created: 2026-11-20
tags: [research, quota]
source: "docs/srs/SRS.docx, section 2.5 and 4.7"
author: HanishPenumarti (AI-assisted setup)
requirements: [FR-7.1, FR-7.3, FR-7.4, TQ-6]
---

# What should happen when a workflow exceeds its budget?

- Estimate the whole workflow before its first API request. Compare its cost with the budget available to this installation and protect the playlist creation reserve from reads.
- Reject an over-budget workflow up front. Tell the caller both the estimated units required and the units remaining.
- Test the rejection with a recording or mock provider: assert that the caller receives the cost figures and the provider receives zero calls.

## Why it matters for YTI-MCP

TQ-6 requires a check on provider calls. An error returned after a search would already have spent quota.

Source: [Project SRS](../../docs/srs/SRS.docx), section 2.5 and 4.7. Tracking: [issue #14](https://github.com/Nikhil85587/yti-mcp/issues/14).

Related: [[youtube-api-quota]] · [[stage-1-requirements]]
