---
type: area
created: 2026-11-19
tags: [youtube-api, quota]
requirements: [CON-2, FR-7, TQ-5, TQ-6, NFR-1]
---

# YouTube API quota

Source: the SRS (§2.5 CON-2, §3.3, §4.7), from [[project-statement]].

- The project gets **10,000 units/day**, reset at midnight Pacific Time. No extra Cloud projects.
- Shares: **2,000 per installation** × 4 members, **1,500 per live-test run**, **500 unallocated** as a safety margin.
- Costs: `search.list` = 100. `playlists.insert` and `playlistItems.insert` = 50. Every list call = 1.
- **1,000 units are reserved** for playlist creation, so read-only tools cannot spend them (FR-7.4).
- So a proposal can hold at most 19 videos (50 + 19 × 50 = 1,000), per FR-5.2.
- Estimate before every call and reject a workflow that cannot finish (FR-7.3, TQ-6). Implemented in `src/yti_mcp/quota.py`.
- CI never calls the live API. It uses fixtures (TQ-5).
