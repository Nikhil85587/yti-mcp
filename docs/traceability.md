# Traceability matrix (SE-5)

requirement → issue → PR → test → skill → brain note. Update this in every PR that implements or tests a requirement.

| Requirement | Issue | PR | Tests | Skill | Brain note |
|---|---|---|---|---|---|
| FR-1 Similar videos | #8 | | test_video_similarity.py, test_similar_videos.py, test_mcp_server.py | video-to-playlist | [Engagement tiebreaker](../brain/inbox/similar-video-engagement-tiebreaker.md), [ADR-0003](adr/0003-similarity-ranking.md) |
| FR-2 Similar channels | #9 | | test_similar_channels.py, test_mcp_server.py | | [Channel eligibility](../brain/inbox/similar-channel-candidate-eligibility.md), [ADR-0003](adr/0003-similarity-ranking.md) |
| FR-3 Recommendations | #10 | | | | [project-statement](../brain/resources/project-statement.md), [recommendation-diversity](../brain/inbox/recommendation-diversity.md), [recommendation-channel-cap-and-cold-start](../brain/inbox/recommendation-channel-cap-and-cold-start.md) |
| FR-4 Engagement analysis | #11 | | | video-to-playlist (step 5) | [project-statement](../brain/resources/project-statement.md), [engagement-trend-timestamps](../brain/inbox/engagement-trend-timestamps.md), [engagement-period-comparison-and-buckets](../brain/inbox/engagement-period-comparison-and-buckets.md) |
| FR-5 Playlist creation | #12 | | | video-to-playlist | project-statement |
| FR-6 Auth and account status | #13 | | | | |
| FR-7 Quota management | #14 | #31, #32 | `tests/unit/test_quota.py`, `tests/integration/test_quota_guard.py`, `tests/system/test_mcp_server.py` (quota) | video-to-playlist (SK-1.1) | [youtube-api-quota](../brain/areas/youtube-api-quota.md), [quota-preflight-rejection](../brain/inbox/quota-preflight-rejection.md) |
| FR-8 Video summary | #15 | #32 | `tests/unit/test_chapters.py`, `tests/system/test_mcp_server.py` (get_video_details) | video-to-playlist (step 1), local-check | [metadata-only-video-summaries](../brain/inbox/metadata-only-video-summaries.md) |
| SE-6 Provider interface | #7 | #30 | `tests/integration/test_live_provider.py`, `tests/integration/test_fixture_provider.py` | | ADR-0002, [interfaces](interfaces.md) |
| Shared contracts, MCP server, common errors (NFR-5) | #28 | #29, #32 | `tests/unit/test_ids.py`, `tests/unit/test_models.py`, `tests/system/test_mcp_server.py` | | [interfaces](interfaces.md) |
| TQ-4 / SEC-1..5 | #16 | | Partial: `tests/integration/test_live_provider.py` (quotaExceeded, rate limits, youtubeSignupRequired, expired sign-in), `tests/unit/test_ids.py` (SEC-3), `tests/system/test_mcp_server.py` (SEC-4 injection fixture) | | |
| SK-1 video-to-playlist | #17 | | | video-to-playlist | project-statement |
| SK-2 local-check | #6 | | | local-check | [sdlc-requirements](../brain/resources/sdlc-requirements.md) |
| SK-3 brain-ingest | #1 | | `scripts/validate_brain.py`, [skill-evaluations](skill-evaluations.md) | brain-ingest | [sdlc-requirements](../brain/resources/sdlc-requirements.md) |
| SK-4 / SK-5 brain-refine/query | #5 | | | brain-refine, brain-query | sdlc-requirements |
| SE-2 Design docs | #3 | | | | |
| SB-2 Stage review | #2 | | | | [stage-1-requirements](../brain/projects/stage-1-requirements.md), [stage-1-review](../brain/projects/stage-1-review.md) ||