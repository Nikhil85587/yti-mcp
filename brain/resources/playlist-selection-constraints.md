---
type: research
created: 2026-11-20
tags: [research, playlist]
source: "docs/srs/SRS.docx, section 4.5 and 6.4"
author: HanishPenumarti (AI-assisted setup)
requirements: [FR-5, FR-7]
---

# Which constraints must a proposed playlist meet?

- Require a topic and reject impossible inputs. The project caps proposals at 19 videos to fit the default 1,000-unit creation reserve.
- Respect maximum video length, availability, language and the applicable Shorts and low-view filters. The default tolerance for total duration is ten percent either side of the target.
- Match the requested BCP 47 language against default audio language first, then metadata language. Exclude unknown language unless the user allows it.
- Show the selected videos, relevance, durations, total runtime, estimated creation cost and any unmet constraint. Privacy defaults to private.

## Why it matters for YTI-MCP

FR-5 distinguishes hard filters from preferences. A higher relevance score cannot rescue a candidate that fails the requested language filter.

Source: [Project SRS](../../docs/srs/SRS.docx), section 4.5 and 6.4. Tracking: [issue #12](https://github.com/Nikhil85587/yti-mcp/issues/12).

Related: [[youtube-api-quota]] · [[stage-1-requirements]]
