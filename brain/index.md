---
type: index
created: 2026-11-19
tags: [index]
---

# YTI-MCP second brain

Entry point for the team vault. The schema and rules are in [[README]], and every skill run is recorded in [[log]].

## Projects (active)
- [[stage-1-requirements]]: SRS, brain setup, AGENTS.md, repo and CI skeleton
- [[stage-1-review]]: Stage 1 retrospective — what worked, what did not, and what to change (SB-2)
- [[stage-2-review]]: Design, skill evaluations and Stage 3 follow-up (SB-2)
- [[stage-3-review]] — Testing, CI and skill evaluation retrospective (SB-2)
- [[stage-4-review]] — Live demonstration and release retrospective (SB-2)

## Areas (ongoing)
- [[youtube-api-quota]]: quota budget and how we share it (CON-2, FR-7)
- [[quota-preflight-rejection]]: when to reject a workflow before calling YouTube (FR-7, TQ-6)
- AI sessions: [[2026-11-19-repo-setup]], [[2026-11-26-core-server]]

## Resources (reference)
- [[project-statement]]: distilled YouTube MCP project statement (FR-1 to FR-5, TQ-1 to TQ-6)
- [[sdlc-requirements]]: distilled SDLC rules (SB, SE, CI, stage deliverables)
- [[public-metadata-cache-retention]]: public cache design and retention (NFR-8)
- [[playlist-generation-and-creation]]: proposal lifecycle (FR-5)
- [[video-to-playlist-agent-skill]]: workflow and verification cases (SK-1)

## Inbox
New notes from `brain-ingest` land in `inbox/` until `brain-refine` files them. The Stage 2 filing pass moved the existing research into Resources and the quota preflight note into Areas.

## Stage 1 research questions

- [[similar-video-ranking|How are similar videos ranked?]]
- [[similar-video-engagement-tiebreaker|When should engagement change the order of two similar videos?]]
- [[similar-channel-profiles|How do we compare channels?]]
- [[similar-channel-candidate-eligibility|Which channels qualify for similar-channel results?]]
- [[recommendation-diversity|How does personalization avoid repeating a user's library?]]
- [[recommendation-channel-cap-and-cold-start|How are per-channel caps and cold-start fallbacks enforced in recommendations?]]
- [[engagement-trend-timestamps|Which dates do engagement trends actually measure?]]
- [[engagement-period-comparison-and-buckets|How do engagement trends assign timestamps, bucket durations and compare periods using only list calls?]]
- [[playlist-selection-constraints|Which constraints must a proposed playlist meet?]]
- [[playlist-write-confirmation|What authorizes a playlist write?]]
- [[playlist-partial-retries|How should a partially created playlist be retried?]]
- [[incremental-oauth-scopes|When does YTI-MCP need permission to manage a playlist?]]
- [[metadata-only-video-summaries|What evidence can a video summary use?]]

See [[2026-11-20-vault-setup]] for the Stage 1 example and [[2026-12-02-stage-2-second-brain]] for the Stage 2 filing and query walkthrough.

## Implementation sessions

- [[2026-11-28-a1-similarity|Video and channel similarity implementation]]
- [[13-oauth]]
- [[12-playlist-proposal]]
- [[17-video-to-playlist]]
- [[6-local-check]]
- [[10-recommendations]]
- [[11-engagement-analysis]]
- [[5-second-brain-skills]]
- [[2026-12-03-stage-3-release]] — Resources, usability and cache-retention verification.
- [[2026-12-04-stage-4-rehearsal]] — Fixture demonstration, live public check and FR-1.10 walkthrough.
