# Stage 3 testing plan and results

The test plan follows [SRS v0.4](srs/SRS.docx) §6.3 and requirements TQ-1 through TQ-8. The acceptance baseline is `main` at [`ecd069f`](https://github.com/Nikhil85587/yti-mcp/commit/ecd069f35e7b42b0e9d3add062bfca682df3c643), which passed **248 offline tests** on Windows and the [GitHub CI matrix](https://github.com/Nikhil85587/yti-mcp/actions/runs/47038645371).

## Test plan

| Scope | Acceptance evidence |
| --- | --- |
| Unit and integration (TQ-1, TQ-2) | Test ranking, filtering, selection, and quota rules in isolation. Test interactions with fixture providers, mocked HTTP, SQLite and the keyring boundary. |
| MCP system tests (TQ-3) | Invoke each of FR-1 through FR-5 through the actual MCP client interface. Assert successful behavior, structured results and meaningful errors. Use synthetic account data and fixture-only playlist writes. |
| Negative cases and quota (TQ-4, TQ-6) | Cover malformed inputs, unavailable videos, hidden or missing metadata, quota exhaustion, missing YouTube channel, expired authorization and rate limits. Assert that rejected requests issue zero upstream calls where required. |
| Security and privacy (SEC-1 to SEC-5) | Verify OAuth scopes and credential storage with mocks, CI secret scanning, input validation, user-originated write approval, and the synthetic-data and logging boundaries. |
| Performance and portability (NFR-6, NFR-7) | Run offline CI and the stdio smoke probe on Windows, Linux and macOS. Measure fixture-backed MCP calls at p95 against 5 seconds for reads and 15 seconds for playlist proposal creation. |
| Skill evaluation and defects (TQ-7, TQ-8) | Record the fixture-backed `video-to-playlist` evaluation and refresh the other skill evidence in [skill evaluations](skill-evaluations.md). Link significant defects to regression tests in the [defect log](defects.md). |

Regular CI uses fixtures or mocks. The [separate live workflow](../.github/workflows/live-tests.yml) uses its allotted quota. Record whether the live check ran, skipped, or failed independently of the offline results.

## FR-1 and FR-2 cases

| Requirement | Case and expected outcome | Evidence |
| --- | --- | --- |
| FR-1.1, FR-2.1, SEC-3 | Resolve supported video and channel references. Reject malformed or oversized references with `invalid_input` and a next step. Reject invalid limits or types before a provider call. | [ID parser tests](../tests/unit/test_ids.py), [MCP system tests](../tests/system/test_mcp_server.py), [Stage 3 validation](../tests/system/test_stage_3_similarity.py) |
| FR-1.2–7 | Build the candidate query from seed metadata and its known category. Remove duplicates and unavailable results. Explain ranked matches and warn when the seed lacks tags. | [Video integration tests](../tests/integration/test_similar_videos.py), [video scoring tests](../tests/unit/test_video_similarity.py), [MCP system tests](../tests/system/test_mcp_server.py) |
| FR-1.8–10 | Verify Shorts inclusion rules, the 99/100-view boundary, the inclusive similarity margin, and neutral treatment of hidden engagement counts. | [Video integration tests](../tests/integration/test_similar_videos.py), [video scoring tests](../tests/unit/test_video_similarity.py) |
| FR-2.2–5 | Profile recent uploads, use both candidate sources, exclude the seed and channels without public uploads, and return top features in deterministic order when scores tie. | [Channel integration tests](../tests/integration/test_similar_channels.py), [MCP system tests](../tests/system/test_mcp_server.py) |
| NFR-4, SEC-5 | Scan checked-in JSON for email and credential patterns and verify the signed-in fixture uses synthetic identities, likes and subscriptions. Exercise an unexpected provider failure and check that its private marker reaches neither logs nor the MCP result. | [Fixture and log privacy tests](../tests/system/test_fixture_privacy.py) |
| NFR-7 | Measure fixture-backed calls with a fresh application context per sample and time each request after MCP session initialization. | [Timed similarity tests](../tests/system/test_stage_3_similarity.py) |

## Local execution to date

The Stage 3 FR-1/FR-2 and privacy work was checked on Windows with Python 3.12.14 using a local checkout of `ecd069f` plus the changes in this workstream. The targeted run passed **21 tests** and the full offline suite passed **263 tests**. Ruff lint and format checks and mypy passed.

| Tool | Fixture samples | Local p95 | SRS limit |
| --- | ---: | ---: | ---: |
| `find_similar_videos` | 20 | 0.009817 s | 5 s |
| `find_similar_channels` | 20 | 0.017285 s | 5 s |

Run the full suite and the Stage 3 similarity timings from an activated development environment:

```bash
python -m pytest -q
python -m pytest -q -s tests/system/test_stage_3_similarity.py
python scripts/validate_skills.py
python scripts/validate_brain.py
```

## FR-3 and FR-4 cases and local results

The account workstream reused the MCP client and fixture provider with generated synthetic account activity. The local Windows run used Python 3.12.14 and the merged baseline [`56b9253`](https://github.com/Nikhil85587/yti-mcp/commit/56b9253000413bab5e315a849fb04ef667ec4638) plus the changes for [#10](https://github.com/Nikhil85587/yti-mcp/issues/10) and [#11](https://github.com/Nikhil85587/yti-mcp/issues/11). The three targeted modules passed **13 tests** and the full offline run passed **276 tests**. Ruff lint, formatting and mypy passed. The OS matrix and teammate verification are pending for this draft.

| Requirement | Case and observed outcome | Evidence |
| --- | --- | --- |
| FR-3.1–7 | Requires sign-in before provider calls. Candidates come from the leading categories and subscribed uploads. Liked, saved, private, short and low-view videos are excluded. Results explain their scores. The creator cap is enforced and any relaxation is disclosed. Equal scores use engagement. An empty account yields a seed-video fallback without search. | [Account unit checks](../tests/unit/test_account_analysis.py), [account integration tests](../tests/integration/test_account_tools.py), [account MCP tests](../tests/system/test_stage_3_account.py) |
| FR-4.1–5 | March has four publication-dated likes. June has two playlist additions and one subscription. The total changes by −1 and the Education share by +50 percentage points. All four duration boundaries are covered and an empty period returns a clear explanation. The provider uses list calls only. | [Account unit checks](../tests/unit/test_account_analysis.py), [account integration tests](../tests/integration/test_account_tools.py), [account MCP tests](../tests/system/test_stage_3_account.py) |
| TQ-6 | The recommendation preflight accounts for both category searches and rejects an insufficient budget before any provider call. | [Category discovery and quota regression](../tests/integration/test_account_tools.py) |

| Tool | Fixture samples | Local p95 | SRS limit |
| --- | ---: | ---: | ---: |
| `recommend_videos` | 20 | 0.064036 s | 5 s |
| `analyse_engagement` | 20 | 0.030180 s | 5 s |

Yashaswini reproduced the FR-3 and FR-4 checks in GitHub Codespaces on Linux using fixture mode. The targeted suite passed all 13 tests in 2.05 seconds, and the full offline suite passed all 276 tests in 5.81 seconds. Across 20 samples per tool, p95 was 0.009719 s for `recommend_videos` and 0.006283 s for `analyse_engagement`, both below the 5-second SRS target. Ruff lint and format checks, mypy, and validation of all 5 skills and 42 vault notes also passed.

The [Stage 3 vault skill evaluation](skill-evaluations.md#stage-3-second-brain-skill-evaluations) records the scratch-vault replay for `brain-ingest`, `brain-refine`, and `brain-query`.

## FR-6 through FR-8 cases and local results

The local Windows run used Python 3.12 and merged baseline [`aea77c7`](https://github.com/Nikhil85587/yti-mcp/commit/aea77c76383decc704e341378ec134424810e544) plus this patch. The targeted suite passed **120 tests**. The full offline suite passed **286 tests**, with **one live test deselected**. Ruff, mypy, both repository validators and the fixture stdio smoke check passed.

| Requirement | Case and observed outcome | Evidence |
| --- | --- | --- |
| FR-6.1 to FR-6.5, CON-7, SEC-1 | Mocked consent starts read-only with PKCE. A pending write enables the manage scope upgrade. `invalid_grant` points to sign-in. Account status reports scopes and channel presence without exposing tokens. Sign-out deletes local credentials regardless of remote revocation, with a clear CLI outcome when confirmation fails. | [OAuth regressions](../tests/unit/test_oauth.py), [MCP account status](../tests/system/test_mcp_server.py), [defect log](defects.md) |
| FR-7.1 to FR-7.5, TQ-6 | Published costs, persistent per-tool accounting, Pacific-day rollover, playlist reserve and quota status passed. The recommendation estimate includes both category searches, and an insufficient budget produces zero provider calls. | [Quota unit tests](../tests/unit/test_quota.py), [quota guard](../tests/integration/test_quota_guard.py), [account tools](../tests/integration/test_account_tools.py), [MCP quota status](../tests/system/test_mcp_server.py) |
| FR-8.1 to FR-8.2, SEC-4 | The fixture MCP response reports chapter titles and offsets, marks the result metadata-only and tells the caller to label any summary accordingly. Chapter text is identified as untrusted. | [Chapter parser](../tests/unit/test_chapters.py), [MCP metadata case](../tests/system/test_mcp_server.py) |

| Tool | Fixture samples | Local p95 | SRS limit |
| --- | ---: | ---: | ---: |
| `auth_status` | 20 | 0.004069 s | 5 s |
| `get_quota_status` | 20 | 0.002725 s | 5 s |
| `get_video_details` | 20 | 0.005431 s | 5 s |

I reproduced the provider checks in GitHub Codespaces on Linux with Python 3.14. The targeted suite passed all 120 tests in 4.34 seconds, and the full offline suite passed all 286 tests in 7.12 seconds, with one live test deselected. Across 20 fixture samples per tool, p95 was 0.003121 s for auth_status, 0.003427 s for get_quota_status, and 0.008488 s for get_video_details. Ruff lint and formatting checks passed, and mypy reported no issues in 31 source files. The validators reported zero errors across 5 skills and 43 vault notes. The stdio smoke check initialized the server and returned the expected fixture video.

**Live check**. [Live API tests](https://github.com/Nikhil85587/yti-mcp/actions/runs/47134326281) passed on `fix/stage-3-live-smoke`. The smoke test retrieved the expected public video and its category and verified a two-unit quota charge.

## FR-5 playlist cases and local results

The local Windows run used Python 3.12, [merged baseline `0193e15`](https://github.com/Nikhil85587/yti-mcp/commit/0193e15f2d45f83e40b51d51c2dfd9121afc1bd0), and the changes in this handoff. The targeted suite passed **56 tests**. The full offline suite passed **296 tests**, with **one live test deselected**. Ruff, mypy, both validators, and the fixture stdio smoke check passed.

| Requirement | Observed result | Evidence |
| --- | --- | --- |
| FR-5.1 to FR-5.6 | Fixture tests rejected infeasible constraints, checked duration and language filters, and exercised proposal privacy, selection, cost, channel-cap disclosure, and the 15-minute expiry boundary. | [Selection tests](../tests/unit/test_playlist_selection.py), [playlist MCP checks](../tests/system/test_stage_3_playlist.py) |
| FR-5.7 to FR-5.8, NFR-2, SEC-4 | Modern and legacy MCP clients prompted for the exact proposal. Cancellation, decline and untrusted titles produced zero writes. On approval, the server created one private playlist and inserted the two fixture videos in order. Without a YouTube channel, the confirmed request returned an actionable error before any insert. | [Playlist MCP checks](../tests/system/test_stage_3_playlist.py) |
| FR-5.9, TQ-4 | After a confirmed first insert and a rate-limited second insert, the server reported the partial result. Reconfirmation resumed at the missing item in the same playlist. The existing system test also verified that an uncertain write is blocked from automatic retry. | [Recovery replay](../tests/system/test_stage_3_playlist.py), [uncertain write test](../tests/system/test_mcp_server.py) |
| SK-1, TQ-7 | A scripted MCP client replayed the skill's quota, seed metadata, discovery, proposal, approval, creation, and summary steps. | [Skill evaluation and observed outcomes](skill-evaluations.md#stage-3-video-to-playlist-skill-evaluation) |

The fixture-backed `build_playlist_proposal` p95 was **0.009975 s** across 20 fresh contexts, below the **15 s** NFR-7 limit. Timing began after MCP session initialization.

<!-- keyur-stage-3-codespaces:start -->
In GitHub Codespaces on Linux, `Kulkarnikeyur` ran the fixture checks with Python 3.14.2. The targeted suite passed 56 tests in 4.83 seconds. The full offline suite passed 296 tests in 7.63 seconds, with one live test deselected. The `build_playlist_proposal` p95 was 0.005910 s across 20 samples, below the 15 s limit. Ruff lint passed and all 135 files were already formatted. Mypy found no issues in 31 source files. The validators reported zero errors across 5 skills and 44 vault notes. The stdio smoke check initialized the server and returned the expected fixture video.
<!-- keyur-stage-3-codespaces:end -->

## Negative and security checks

The Windows fixture run on [`bb278ae`](https://github.com/Nikhil85587/yti-mcp/commit/bb278ae8a7437a6a0868e40f9864417b582587c4) plus these changes passed **193 targeted tests** and **344 offline tests**, with one live test deselected. Ruff lint and format checks and mypy passed.

| Requirement | Evidence |
| --- | --- |
| TQ-4 | [MCP boundary cases](../tests/system/test_mcp_server.py) cover unavailable videos, missing tags and hidden counts. [Mocked provider cases](../tests/integration/test_live_provider.py) cover Google quota exhaustion, rate limiting, missing channels and expired credentials. |
| SEC-1 and SEC-2 | [OAuth tests](../tests/unit/test_oauth.py) verify read-only consent, a pending upgrade for writes and keyring storage. [CI](../.github/workflows/ci.yml) runs secret scanning per PR. |
| SEC-3 | [Generated invalid-argument cases](../tests/system/test_stage_3_invalid_inputs.py) exercise tool inputs and nested period, playlist and quota fields. Rejections preserve zero provider calls and zero quota consumption. Oversized proposal IDs are rejected before opening an approval prompt. |
| SEC-4 | [Playlist replay](../tests/system/test_stage_3_playlist.py) checks separate user confirmation with an untrusted title, plus decline and cancellation. |
| SEC-5 | [Fixture and log checks](../tests/system/test_fixture_privacy.py) scan committed JSON and test the error path with synthetic email, channel name and token markers. |

## Stage 3 retrospective

The [Stage 3 review](../brain/projects/stage-3-review.md) records what worked, what failed, and what to change for Stage 4.

## Evidence to add before release

See the [Stage 3 review below](#stage-3-usability-and-retention-review) for resource, usability and retention evidence. Record the final three-platform CI run at the Stage 4 release commit in #18.

## Stage 3 usability and retention review

| Requirement | Review and evidence |
|---|---|
| SRS §3.3 | The [resource system tests](../tests/system/test_resources.py) discover both templates and all four fixed URIs using an MCP client and check the JSON content of each read. Signed-out personal reads, malformed IDs and a four-unit read with three spendable units each return a next step with zero provider calls. |
| NFR-5 | The [ranked-output checks](../tests/system/test_mcp_server.py) exercise nonempty lists and inspect each result. Similar videos and channels report their three contributing signals. Recommendations name the strongest profile signal. The [playlist checks](../tests/system/test_stage_3_playlist.py) verify that expired proposals direct the user to request a fresh proposal. |
| NFR-8, public scope | The default is off. The [mocked provider tests](../tests/integration/test_live_provider.py) check cache reuse after restart, separate video/channel keys, and exclusion of OAuth reads, private, unlisted and missing videos. |
| NFR-8, expiry | The controlled clock reaches the 24-hour boundary and the provider refetches both expired rows. The [CLI tests](../tests/unit/test_cli.py) run `yti cache-prune` with the server stopped, check the database for zero expired rows and verify that the ledger survives. |
| NFR-8, disposal | The CLI purge test removes the working database and sidecars and preserves the quota ledger. To meet the SRS 30-day ceiling on disk, an opted-in installation needs the daily prune job against the same data directory. Purge before prolonged inactivity. Scheduling on an individual deployment is an operator step. |

Local Windows verification on 3 December 2026 passed 359 offline tests with one live test deselected. Ruff lint and formatting, mypy, both repository validators and the fixture stdio probe passed.

The [Stage 3 baseline CI run](https://github.com/Nikhil85587/yti-mcp/actions/runs/47161253952) passed on Windows, Linux and Intel macOS. Check the CI run attached to the release PR for the resource changes.
