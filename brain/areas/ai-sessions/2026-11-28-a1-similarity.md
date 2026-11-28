---
type: ai-session
created: 2026-11-28
author: HanishPenumarti
tags: [ai-session, ranking, testing]
requirements: [FR-1, FR-2, TQ-1, TQ-2, TQ-3, TQ-6, SB-3]
---

# Video and channel similarity implementation

Team A1 used AI assistance to turn the SRS ranking rules into two public MCP tools and a proposed [ranking ADR](../../../docs/adr/0003-similarity-ranking.md). [Issue #4](https://github.com/Nikhil85587/yti-mcp/issues/4) records the design, [#8](https://github.com/Nikhil85587/yti-mcp/issues/8) covers videos and [#9](https://github.com/Nikhil85587/yti-mcp/issues/9) covers channels.

- [[similar-video-engagement-tiebreaker]] supplied the near-tie example. Pairwise comparisons can form cycles across three videos. The implementation groups by distance from the highest remaining score and keeps hidden counts in their similarity-order slots.
- [[similar-channel-candidate-eligibility]] supplied the small-channel test. The original second-channel fixture had a channel record and a public video but lacked the uploads playlist connecting them. The added synthetic fixture exercises the full provider path.
- Offline tests cover structured results through an MCP client, discovery through video creators, an unavailable seed, and preflight rejection before provider calls. Review the ADR weights and candidate-search quality before judging real-world relevance from fixture results.
