# Traceability matrix (SE-5)

requirement → issue → PR → test → skill → brain note. Update this in every PR that implements or tests a requirement.

| Requirement | Issue | PR | Tests | Skill | Brain note |
|---|---|---|---|---|---|
| FR-1 Similar videos | #8 | #35 | test_video_similarity.py, test_similar_videos.py, test_mcp_server.py, [Stage 3 cases](testing.md#fr-1-and-fr-2-cases) | video-to-playlist | [Engagement tiebreaker](../brain/resources/similar-video-engagement-tiebreaker.md), [ADR-0003](adr/0003-similarity-ranking.md) |
| FR-2 Similar channels | #9 | #36 | test_similar_channels.py, test_mcp_server.py, [Stage 3 cases](testing.md#fr-1-and-fr-2-cases) | | [Channel eligibility](../brain/resources/similar-channel-candidate-eligibility.md), [ADR-0003](adr/0003-similarity-ranking.md) |
| FR-3 Recommendations | #10 | #40 | [Stage 3 FR-3 cases and p95](testing.md#fr-3-and-fr-4-cases-and-local-results) | | [project-statement](../brain/resources/project-statement.md), [recommendation-diversity](../brain/resources/recommendation-diversity.md), [recommendation-channel-cap-and-cold-start](../brain/resources/recommendation-channel-cap-and-cold-start.md) |
| FR-4 Engagement analysis | #11 | #42 | [Stage 3 FR-4 cases and p95](testing.md#fr-3-and-fr-4-cases-and-local-results) | video-to-playlist (step 5) | [project-statement](../brain/resources/project-statement.md), [engagement-trend-timestamps](../brain/resources/engagement-trend-timestamps.md), [engagement-period-comparison-and-buckets](../brain/resources/engagement-period-comparison-and-buckets.md) |
| FR-5 Playlist creation | #12, #17 | #41, #58 | `tests/unit/test_playlist_selection.py`, `tests/system/test_mcp_server.py`, `tests/unit/test_quota.py`, [Stage 3 playlist cases and timing](testing.md#fr-5-playlist-cases-and-local-results) | video-to-playlist | [playlist-selection-constraints](../brain/resources/playlist-selection-constraints.md), [playlist-write-confirmation](../brain/resources/playlist-write-confirmation.md), [playlist-partial-retries](../brain/resources/playlist-partial-retries.md) |
| FR-6 Auth and account status | #13 | #38, #54 | [OAuth unit and CLI tests](../tests/unit/test_oauth.py), [MCP account status](../tests/system/test_mcp_server.py), [Stage 3 evidence](testing.md#fr-6-through-fr-8-cases-and-local-results) | | [Incremental OAuth scopes](../brain/resources/incremental-oauth-scopes.md), [ADR-0005](adr/0005-oauth-storage.md) |
| FR-7 Quota management | #14 | #31, #32 | `tests/unit/test_quota.py`, `tests/integration/test_quota_guard.py`, `tests/system/test_mcp_server.py` (quota), [recommendation budget regression](../tests/integration/test_account_tools.py), [Stage 3 evidence](testing.md#fr-6-through-fr-8-cases-and-local-results) | video-to-playlist (SK-1.1) | [youtube-api-quota](../brain/areas/youtube-api-quota.md), [quota-preflight-rejection](../brain/areas/quota-preflight-rejection.md) |
| FR-8 Video summary | #15 | #32 | `tests/unit/test_chapters.py`, `tests/system/test_mcp_server.py` (get_video_details), [Stage 3 evidence](testing.md#fr-6-through-fr-8-cases-and-local-results) | video-to-playlist (step 1), local-check | [metadata-only-video-summaries](../brain/resources/metadata-only-video-summaries.md) |
| SE-6 Provider interface | #7 | #30 | `tests/integration/test_live_provider.py`, `tests/integration/test_fixture_provider.py` | | ADR-0002, [interfaces](interfaces.md) |
| NFR-8 Public metadata cache and retention | #7 | #44 (design), #50 (implementation) | `tests/integration/test_live_provider.py`, `tests/unit/test_cli.py` | | [Cache retention research](../brain/resources/public-metadata-cache-retention.md), [ADR-0006](adr/0006-cache-retention.md) |
| Shared contracts, MCP server, common errors (NFR-5) | #28 | #29, #32 | `tests/unit/test_ids.py`, `tests/unit/test_models.py`, `tests/system/test_mcp_server.py` | | [interfaces](interfaces.md) |
| TQ-4 / SEC-1..5 | #16 | #52, #54, #58, #59 | [Stage 3 security test evidence](testing.md#negative-and-security-checks), [invalid MCP arguments](../tests/system/test_stage_3_invalid_inputs.py), [fixture and log privacy](../tests/system/test_fixture_privacy.py) | video-to-playlist | [Stage 3 security verification](../brain/areas/ai-sessions/2026-12-03-stage-3-security-testing.md) |
| NFR-4 / SEC-5 Fixture and log privacy | #16 | #52, #59 | [Fixture and log privacy tests](../tests/system/test_fixture_privacy.py), [defect log](defects.md) | | [Stage 3 verification session](../brain/areas/ai-sessions/2026-12-03-stage-3-similarity-testing.md) |
| TQ-5 Controlled live API smoke | #15 | #54, #55, #56 | [Public metadata and two-unit charge](../tests/integration/test_public_live_smoke.py), [separate workflow](../.github/workflows/live-tests.yml), [execution record](testing.md#fr-6-through-fr-8-cases-and-local-results) | | [Provider verification](../brain/areas/ai-sessions/2026-12-03-stage-3-provider-testing.md) |
| NFR-7 Fixture timings | #16, #10, #11, #15, #17 | #52, #53, #54, #58 | [FR-1 and FR-2 timing evidence](testing.md#local-execution-to-date), [FR-3 and FR-4 timing evidence](testing.md#fr-3-and-fr-4-cases-and-local-results), [FR-6 through FR-8 timing evidence](testing.md#fr-6-through-fr-8-cases-and-local-results), [playlist proposal timing](testing.md#fr-5-playlist-cases-and-local-results). | | [Similarity verification](../brain/areas/ai-sessions/2026-12-03-stage-3-similarity-testing.md), [Account verification](../brain/areas/ai-sessions/2026-12-03-stage-3-account-testing.md) |
| SK-1 video-to-playlist | #17 | #41, #58 | [Fixture MCP replay](../tests/system/test_stage_3_playlist.py), [Stage 3 evaluation](skill-evaluations.md#stage-3-video-to-playlist-skill-evaluation) | video-to-playlist | [video-to-playlist-agent-skill](../brain/resources/video-to-playlist-agent-skill.md) |
| SK-2 local-check | #6 | #47 | [Stage 2 evaluation](skill-evaluations.md#stage-2-local-check-evaluation), fixture stdio smoke check in CI | [local-check](../skills/local-check/SKILL.md) | [sdlc-requirements](../brain/resources/sdlc-requirements.md) |
| SK-3 brain-ingest | #1 | #26, #27 | `scripts/validate_brain.py`, [skill-evaluations](skill-evaluations.md) | brain-ingest | [sdlc-requirements](../brain/resources/sdlc-requirements.md) |
| SK-4 / SK-5 brain-refine/query | #5 | #43, #46 | [Stage 2 evaluations](skill-evaluations.md#stage-2-second-brain-skill-evaluations) | [brain-refine](../skills/brain/brain-refine/SKILL.md), [brain-query](../skills/brain/brain-query/SKILL.md) | [sdlc-requirements](../brain/resources/sdlc-requirements.md) |
| SE-2 Design docs | #3 | #45 | [Design and verification links](design.md#verification-links) | | [Stage 2 review](../brain/projects/stage-2-review.md) |
| SB-2 Stage review | #2, #16 | #26, #48, #60 | Stage retrospectives | brain-query | [Stage 1 review](../brain/projects/stage-1-review.md), [Stage 2 review](../brain/projects/stage-2-review.md), [Stage 3 review](../brain/projects/stage-3-review.md) |
| SRS §3.3 resources, NFR-5 / NFR-8 release review | [#61](https://github.com/Nikhil85587/yti-mcp/issues/61) | [Release PR](https://github.com/Nikhil85587/yti-mcp/pulls?q=is%3Apr+head%3Afeat%2Fstage-3-release-resources) | [Resource reads](../tests/system/test_resources.py), [usability and retention](testing.md#stage-3-usability-and-retention-review) | local-check | [Stage 3 release verification](../brain/areas/ai-sessions/2026-12-03-stage-3-release.md) |

## FR-1.10 walkthrough

The [engagement tiebreaker note](../brain/resources/similar-video-engagement-tiebreaker.md) explains how to handle close similarity scores and hidden counts. [ADR-0003](adr/0003-similarity-ranking.md) records the decision for [#8](https://github.com/Nikhil85587/yti-mcp/issues/8). [PR #35](https://github.com/Nikhil85587/yti-mcp/pull/35) implements it in [rank_videos](../src/yti_mcp/similarity.py). Run `python -m pytest tests/unit/test_video_similarity.py::test_engagement_tiebreak_and_neutral_slot` to verify the ordering. The video-to-playlist skill uses that ranking during discovery.

## FR-1 and FR-2 verification on merged main

Hanish ran the targeted offline checks on Windows on 2026-11-28 at commit [48beab2](https://github.com/Nikhil85587/yti-mcp/commit/48beab2b3611fdd80f0e0b6cde37735ff5f09c48) using Python 3.12.14 and pytest 9.2.0. The MCP and integration tests used synthetic fixtures.

| Check | Result | Elapsed |
|---|---:|---:|
| FR-1 MCP call with a seed video URL | 1 passed | 0.90 s |
| FR-2 MCP calls with a channel handle, ID and URL | 3 passed | 0.67 s |
| Video scoring and filtering, channel discovery and eligibility, quota boundaries | 12 passed | 0.11 s |

All 16 selected cases passed. The run covered offline behavior and used no live YouTube data.
