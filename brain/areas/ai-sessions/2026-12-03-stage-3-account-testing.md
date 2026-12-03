---
type: ai-session
created: 2026-12-03
tags: [stage-3, testing, account-analysis]
requirements: [FR-3, FR-4, NFR-7, TQ-3, TQ-6, TQ-7]
---

# Stage 3 account tools and vault evaluation

Codex assisted with fixture cases for [FR-3](https://github.com/Nikhil85587/yti-mcp/issues/10) and [FR-4](https://github.com/Nikhil85587/yti-mcp/issues/11). The tests reproduced a missing recommendation from the second leading profile category. The fix bounds candidate discovery to two categories and adds the corresponding search and hydration costs to quota preflight.

The [testing record](../../../docs/testing.md#fr-3-and-fr-4-cases-and-local-results) captures the offline test counts and p95 measurements. The [skill evaluation](../../../docs/skill-evaluations.md#stage-3-second-brain-skill-evaluations) records a scratch-vault replay using those synthetic account observations. Related notes include [[recommendation-channel-cap-and-cold-start]], [[engagement-period-comparison-and-buckets]], and [[youtube-api-quota]].
