---
type: research
created: 2026-11-21
tags: [similar-channels, discovery, filtering]
source: "Context/SRS.docx, section 4.2"
author: HanishPenumarti
requirements: [FR-2.2, FR-2.3, FR-2.4, FR-2.5]
---

# Which channels qualify for similar-channel results?

- FR-2.3 gathers candidates through channel search and through the creators of videos similar to the seed channel's recent uploads.
- FR-2.5 excludes the seed channel and any channel with zero public uploads. Apply both checks to candidates from either source.
- FR-2.2 caps the upload titles used for a channel profile at the 50 most recent. A channel with four public uploads can contribute all four titles. Its profile also uses the channel description, keywords and topic categories.

## Why it matters for YTI-MCP

Use this three-candidate fixture to check how eligibility affects the top-N results returned under FR-2.4.

| Candidate | Discovery source | Public uploads | Expected result |
| --- | --- | ---: | --- |
| Seed channel | Its own video appears among similar videos | 30 | Exclude the seed. |
| Channel B | Channel search finds a strong topic match | 0 | Exclude the channel. |
| Channel C | A similar video belongs to this creator | 4 | Keep the channel eligible. |

**Expected result for a request for ten channels: Channel C alone.** The 50-upload cap controls how much evidence goes into a profile. The zero-upload exclusion controls eligibility. This fixture catches a mistaken 50-upload minimum and any attempt to fill the result list with excluded channels.

## Related

[[similar-channel-profiles]] · [SRS section 4.2](../../Context/SRS.docx) · [Issue #9](https://github.com/Nikhil85587/yti-mcp/issues/9)
