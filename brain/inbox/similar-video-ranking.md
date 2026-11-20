---
type: research
created: 2026-11-20
tags: [research, similar]
source: "docs/srs/SRS.docx, section 4.1"
author: HanishPenumarti (AI-assisted setup)
requirements: [FR-1, CON-3]
---

# How are similar videos ranked?

- Similarity is computed locally because the API has no related-videos endpoint.
- Build the search from the seed title, tags and description. Restrict it to the seed category when available.
- The default score weights text cosine similarity at 0.50, topic overlap at 0.20, category at 0.15, duration at 0.10 and same channel at 0.05. Keep the weights configurable and record them in an ADR.
- Return the three largest contributing features per result. With no seed tags, use title and description and disclose the fallback.

## Why it matters for YTI-MCP

FR-1 makes the ranking explainable. A test can verify both the order and the features shown to the learner.

Source: [Project SRS](../../docs/srs/SRS.docx), section 4.1. Tracking: [issue #8](https://github.com/Nikhil85587/yti-mcp/issues/8).

Related: [[project-statement]] · [[stage-1-requirements]]
