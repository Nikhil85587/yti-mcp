---
type: research
created: 2026-11-21
tags: [similar-videos, ranking, engagement]
source: "Context/SRS.docx, section 4.1"
author: HanishPenumarti
requirements: [FR-1.4, FR-1.10]
---

# When should engagement change the order of two similar videos?

- FR-1.4 scores similarity using text, topics, category, duration and channel.
- When two scores are within 0.02 of each other, FR-1.10 ranks the video with higher engagement first. With visible counts, compute engagement as (likes + comments) / views.
- Treat a hidden or disabled count as neutral. The worked example uses visible counts throughout.

## Why it matters for YTI-MCP

Suppose both videos pass the availability, Shorts and minimum-view filters.

| Video | Similarity | Likes | Comments | Views | Engagement |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 0.81 | 180 | 20 | 10,000 | 2% |
| B | 0.80 | 90 | 10 | 2,000 | 5% |

**Expected order: B, A.** The gap is 0.01. B receives five interactions per hundred views, so it wins the tiebreaker even though A has more likes.

Change only A's similarity to 0.84. **Expected order: A, B.** The gap is now 0.04, so the similarity score determines the order. Testing both cases catches an implementation that always sorts by engagement or always ignores it.

## Related

[[similar-video-ranking]] · [SRS section 4.1](../../Context/SRS.docx) · [Issue #8](https://github.com/Nikhil85587/yti-mcp/issues/8)
