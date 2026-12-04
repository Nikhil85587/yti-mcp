---
type: ai-session
created: 2026-12-04
tags: [stage-4, demo, ranking]
requirements: [FR-1.10, SK-1, SK-2, SK-5, TQ-7, SE-5]
---

# Stage 4 rehearsal

Codex ran the skills in a fresh Windows checkout for [issue #18](https://github.com/Nikhil85587/yti-mcp/issues/18). The local MCP client discovered nine tools, four fixed resources and two resource templates. The [evaluation record](../../../docs/skill-evaluations.md#stage-4-rehearsal) includes the fixture results and the separately budgeted live public read.

## Vault question

**How do two similar videos rank when engagement differs or a count is hidden?** Within a similarity gap of 0.02, compare (likes + comments) / views when the counts are visible. In the worked example B scores 0.80 with 5% engagement and beats A at 0.81 with 2%. Raising A to 0.84 puts A first. Hidden or disabled counts are neutral. [[similar-video-engagement-tiebreaker]]

The note describes the hidden-count rule but its worked example uses visible counts. For the implementation walkthrough, [ADR-0003](../../../docs/adr/0003-similarity-ranking.md) specifies keeping the hidden-count video in its similarity-order slot. In [rank_videos](../../../src/yti_mcp/similarity.py) the group is anchored to its highest score. The [regression test](../../../tests/unit/test_video_similarity.py) passed for both sides of the boundary, with orders C/B/A and A/B/C and the hidden-count video B second in each.

The public live read was available through GitHub Actions. The follow-up live session completed desktop OAuth, received explicit approval for a private playlist, and verified its visibility and video order. A separate MCP cancellation made zero writes. See [[playlist-write-confirmation]] and [[stage-4-review]].
