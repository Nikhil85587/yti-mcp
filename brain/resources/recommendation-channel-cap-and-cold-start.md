---
type: research
created: 2026-11-21
tags: [research, recommendation, diversity, cold-start]
source: "docs/srs/SRS.docx, section 4.3"
author: yashaswini450
requirements: [FR-3, CON-3, CON-7, TQ-1, TQ-4]
---

# How are per-channel caps and cold-start fallbacks enforced in recommendations?

- Require `youtube.readonly` OAuth access (`FR-3.1`, `CON-7`) to build the user interest profile (TF-IDF centroid, category weights and channel weights) from liked videos, subscriptions and the user's playlists (`FR-3.2`).
- Pull candidate videos from the profile's top terms and categories plus recent uploads from up to 25 subscribed channels in API default relevance order (`FR-3.3`), then remove any video already liked or saved to a playlist (`FR-3.4`) and apply the Shorts filter (`FR-1.8`), low-view filter (`FR-1.9`) and engagement tiebreaker (`FR-1.10`, `FR-3.7`).
- Cap each channel at $\lceil N / 3 \rceil$ of the requested $N$ recommendations (`FR-3.5`). For $N = 10$, at most $\lceil 10 / 3 \rceil = 4$ recommendations may come from any single channel.
- Relax the per-channel cap only when the filtered pool across all other channels cannot fill $N$ items, and explicitly disclose the relaxation in the tool output alongside the per-video recommendation reason (`FR-3.5`, `FR-3.6`).
- If the authorised account has zero liked videos, zero subscriptions and zero user playlists, do not call `search.list`; return a structured cold-start response explaining that there is not enough profile data and directing the client to `find_similar_videos` (`FR-1`) with a seed video instead (`FR-3` error handling, `NFR-5`).

## Worked example and test expectations

- **Worked example (cap and relaxation for $N = 10$):** Suppose after removing already-liked/saved videos (`FR-3.4`) and Shorts/low-view items (`FR-3.7`), Channel A has 7 high-scoring candidates and Channels B and C have 4 candidates each (15 total). Under `FR-3.5`, the selector picks the top 4 from Channel A and fills the remaining 6 slots from Channels B and C (`relaxation_applied: false`). If Channels B and C instead had only 3 candidates combined (10 total across all channels), the selector takes 4 from Channel A, all 3 from B and C, and then relaxes the cap to include 3 additional candidates from Channel A so all 10 slots are filled, setting `relaxation_applied: true` with an explicit explanation.
- **Unit and negative test expectations (`TQ-1`, `TQ-4`):**
  1. Verify that for $N = 10$ with sufficient multi-channel candidates, no `channel_id` appears more than 4 times and every item includes a non-empty `reason` string (`FR-3.5`, `FR-3.6`).
  2. Verify that when post-filter candidates from other channels are fewer than $N - \lceil N / 3 \rceil$, the cap relaxes deterministically and the response includes the disclosure notice (`FR-3.5`).
  3. Verify that an empty profile (0 likes, 0 subscriptions, 0 playlists) returns an actionable error code and `next_step` pointing to `FR-1` without issuing candidate searches (`NFR-5`).

## Why it matters for YTI-MCP

`FR-3` must balance relevance with creator diversity while handling sparse or empty libraries predictably. Defining the exact $\lceil N / 3 \rceil$ threshold, relaxation disclosure and cold-start fallback gives `recommend_videos` deterministic contracts for unit and system tests.

Source: [Project SRS](../../docs/srs/SRS.docx), section 4.3. Tracking: [issue #10](https://github.com/Nikhil85587/yti-mcp/issues/10).

Related: [[recommendation-diversity]] · [[similar-video-ranking]] · [[incremental-oauth-scopes]] · [[stage-1-requirements]]
