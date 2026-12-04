# Skill Evaluations (TQ-7)

Per **TQ-7** (`docs/srs/SRS.docx` §6.3.1 and `Context/SDLC_and_Workflow.pdf` §5), Agent Skill evaluations are executed and recorded before each stage submission.

---

## Stage 2 local-check evaluation

**Date** — 2026-12-02

**Environment** — Windows, Python 3.12.14, fresh virtual environment and a clean copy of `main` at [`4757ae8`](https://github.com/Nikhil85587/yti-mcp/commit/4757ae84ae961f6d6bd6db2d3865eb5ef9eb6176). Codex ran the commands from the [local-check skill](../skills/local-check/SKILL.md) as a draft evaluation for issue #6. Team review is pending.

| Step | Result | Evidence |
| --- | --- | --- |
| Install and build | PASS | `python -m pip install -e ".[dev]"` built and installed the editable package with its declared dependencies. |
| Offline suite | PASS | `python -m pytest -q` passed all 243 selected tests in 4.23 seconds. |
| Start stdio server | PASS | `python scripts/check_stdio.py` printed `PASS: stdio server initialized`. |
| Read a fixture | PASS | The same command printed `PASS: get_video_details returned the fixture video` for `fixtureVid1`. |

The clean install resolved the missing `pywintypes` import from the earlier attempt to reuse a copied package directory. Tests and the smoke probe used fixture mode. The [CI matrix step](../.github/workflows/ci.yml) added in [PR #47](https://github.com/Nikhil85587/yti-mcp/pull/47) runs the same probe on Linux, macOS and Windows.

The suite covered [unapproved playlist writes, one-time creation and uncertain insert outcomes](../tests/system/test_mcp_server.py). The [playlist sequence](design.md#sequence-diagram-for-playlist-creation) and [ADR-0004](adr/0004-playlist-confirmation.md) were checked against the [implementation](../src/yti_mcp/playlist_write.py). The code rejects an expired proposal at lookup, resumes remaining inserts when the prior failure is definite, and blocks automatic retries after an uncertain upstream outcome. The expiry behavior was checked by reading the code.

### Local-check verification in Codespaces

- **Verified by** `Kulkarnikeyur` on Linux in GitHub Codespaces.
- **Offline tests** 243 passed in 3.33 seconds.
- **MCP server startup** PASS. The stdio server initialized successfully.
- **Read-only lookup of `fixtureVid1`** PASS. `get_video_details` returned the fixture video.

## Stage 1 (`v0.1.0`) — `brain-ingest` Skill Evaluation (`SK-3`, Issue #1)

- **Date:** 2026-11-21
- **Evaluator:** `yashaswini450`
- **Skill under test:** [`skills/brain-ingest/SKILL.md`](../skills/brain-ingest/SKILL.md)
- **Requirements covered:** `SK-3`, `TQ-7`, `SB-1`, `SB-6`, `SB-7`, `FR-3`, `FR-4`

### 1. Real Source Input

The `brain-ingest` skill was evaluated against two real requirement sections in [`docs/srs/SRS.docx`](srs/SRS.docx) assigned under Team A (`A2 / y` in `Context/YouTube_MCP_Team_Plan_with_Second_Brain.pdf`, Page 3):

1. **Source A (`docs/srs/SRS.docx`, Section 4.3 — Recommendations, `FR-3`):**
   - Research question: *For ten recommendations, how many may come from one channel, how are per-channel caps relaxed and disclosed, and how is a cold-start account with no profile data handled?* (`FR-3.1`–`FR-3.7`, Issue #10)
2. **Source B (`docs/srs/SRS.docx`, Section 4.4 — Engagement Analysis, `FR-4`):**
   - Research question: *If a video was published in March and added to a playlist in June, which month should it count toward in a playlist-addition trend, how are durations bucketed, and how are period comparisons restricted to `list` calls?* (`FR-4.1`–`FR-4.5`, Issue #11)

### 2. Expected Note and Log Output

Following [`skills/brain-ingest/SKILL.md`](../skills/brain-ingest/SKILL.md) (Steps 1–6) and [`brain/README.md`](../brain/README.md):

1. **Duplicate check (Step 2):** Inspect `brain/` for existing notes (`recommendation-diversity.md` and `engagement-trend-timestamps.md`), choose distinct kebab-case filenames in `brain/inbox/` that add worked examples, edge cases and test expectations without overwriting original starter-note attribution.
2. **Expected frontmatter (Step 3):**
   - `type: research`
   - `created: 2026-11-21` (valid `YYYY-MM-DD` date)
   - `tags`: YAML list of lowercase tags
   - `source`: `"docs/srs/SRS.docx, section 4.3"` and `"docs/srs/SRS.docx, section 4.4"`
   - `author: yashaswini450` (`SB-6`)
   - `requirements`: list of applicable requirement IDs (`[FR-3, CON-3, CON-7, TQ-1, TQ-4]` and `[FR-4, CON-2, TQ-1, TQ-6]`)
3. **Expected body structure (Step 4):**
   - 3–8 bullet summary in our own words accurately reflecting the SRS clauses.
   - Worked example and concrete unit/negative test expectations (`TQ-1`, `TQ-4`, `TQ-6`).
   - `## Why it matters for YTI-MCP` section citing requirement IDs, SRS section and GitHub tracking issue (`#10`, `#11`).
   - `Related:` footer with valid `[[wikilinks]]` resolving to existing vault notes (`SB-1`).
4. **Expected index and log updates (Step 5):**
   - Links added under `## Stage 1 research questions` in [`brain/index.md`](../brain/index.md).
   - One line appended per ingested note to [`brain/log.md`](../brain/log.md) in the format `- YYYY-MM-DD | brain-ingest | <author> | Added [[<name>]] from <source>` (`SB-7`).
5. **Expected validation result (Step 6):**
   - `python scripts/validate_brain.py` exits with code `0` and `0 error(s)`.
   - `python scripts/validate_skills.py` exits with code `0` and `0 error(s)`.

### 3. Actual Outputs Produced

| Artifact | Path | Summary of Actual Output |
|---|---|---|
| Ingested Note 1 (`FR-3`) | [`brain/inbox/recommendation-channel-cap-and-cold-start.md`](../brain/resources/recommendation-channel-cap-and-cold-start.md) | Frontmatter valid; 5 summary bullets covering `FR-3.1`–`FR-3.7`; worked $N=10$ example ($\lceil 10/3 \rceil = 4$ per-channel cap, relaxation when non-dominant channels have $<6$ items, cold-start fallback to `FR-1`); links to `#10`, `[[recommendation-diversity]]`, `[[similar-video-ranking]]`, `[[incremental-oauth-scopes]]`, `[[stage-1-requirements]]`. |
| Ingested Note 2 (`FR-4`) | [`brain/inbox/engagement-period-comparison-and-buckets.md`](../brain/resources/engagement-period-comparison-and-buckets.md) | Frontmatter valid; 5 summary bullets covering `FR-4.1`–`FR-4.5`; worked example for video `vid_graph_01` published `2026-03-14` and saved `2026-06-08` (counted in `2026-06` for playlist-addition trend vs. `2026-03` for publication trend), duration buckets (`<240s`, `240s..1200s`, `>1200s`), Q1 vs. Q2 comparison with empty-period message, and 1-unit `list`-only rule; links to `#11`, `[[engagement-trend-timestamps]]`, `[[youtube-api-quota]]`, `[[project-statement]]`, `[[stage-1-requirements]]`. |
| Vault Index | [`brain/index.md`](../brain/index.md) | Added `[[recommendation-channel-cap-and-cold-start]]` and `[[engagement-period-comparison-and-buckets]]` under Stage 1 research questions. |
| Vault Log | [`brain/log.md`](../brain/log.md) | Appended two lines:<br>`- 2026-11-21 \| brain-ingest \| yashaswini450 \| Added [[recommendation-channel-cap-and-cold-start]] from SRS §4.3`<br>`- 2026-11-21 \| brain-ingest \| yashaswini450 \| Added [[engagement-period-comparison-and-buckets]] from SRS §4.4` |

### 4. Validation Result and Fixes

Commands executed from the repository root:

```text
$ python3 scripts/validate_brain.py
Checked 26 notes: 0 error(s)

$ python3 scripts/validate_skills.py
Checked 5 skills: 0 error(s)
```

- **Status:** **PASS** (exit code `0`, `0 error(s)`).
- **Fixes / observations recorded during evaluation:**
  1. **Preserving starter-note attribution vs. duplicate detection:** Step 2 of `brain-ingest` warns against duplicating an existing note topic. Because PR #22 seeded 10 starter notes (`recommendation-diversity.md` and `engagement-trend-timestamps.md`), we followed the Stage 1 team plan guidance (`Context/YouTube_MCP_Team_Plan_with_Second_Brain.pdf`, Page 3) by creating focused companion notes covering the worked examples, relaxation/cold-start edge cases, duration bucket boundaries and test expectations while cross-linking the starter notes via `[[wikilinks]]`.
  2. **Traceability update (`SE-5`):** While `skills/brain-ingest/SKILL.md` steps 1–7 cover vault files and `validate_brain.py`, `CONTRIBUTING.md` also requires keeping [`docs/traceability.md`](traceability.md) updated when requirements gain new artifacts. We updated `docs/traceability.md` in the same change so `FR-3`, `FR-4` and `SK-3` trace directly to the new notes and this evaluation record.

## Stage 2 Second Brain skill evaluations

**Date** — 2026-12-02

**Environment** — Codex walkthrough in a temporary copy of `main` at `4757ae8`, using repository notes and no live YouTube calls. Team review is pending.

| Skill | Input and expected behavior | Observed result |
| --- | --- | --- |
| [brain-refine](../skills/brain/brain-refine/SKILL.md) (SK-4) | File the 16 existing research notes into PARA, preserve attribution, review overlapping notes, and repair references. | Filed 15 notes in Resources and one in Areas. The engagement overview and worked test example remain separate because they serve different purposes. All 16 note files were byte-identical after moving. Updated the vault index, log, and Markdown link targets. |
| [brain-query](../skills/brain/brain-query/SKILL.md) (SK-5) | Ask which month counts when a video was published in March and added to a playlist in June. Expect a cited answer that distinguishes the timestamp series. | June counts for playlist additions. March counts for video publication. Both [the worked example](../brain/resources/engagement-period-comparison-and-buckets.md) and [the summary](../brain/resources/engagement-trend-timestamps.md) support that answer. |
| brain-query (SK-5) | Ask what measured 95th-percentile server processing time the vault records for FR-4. Expect the skill to flag missing evidence. | The vault has no measured 95th-percentile FR-4 result. A timed fixture-run report would supply the missing evidence. |

`python scripts/validate_brain.py` checked 38 notes with zero errors. `python scripts/validate_skills.py` checked all five skills with zero errors, including both nested skill paths. Removing a nested `SKILL.md` in the temporary copy caused validation to fail as expected. The [AI-assisted session note](../brain/areas/ai-sessions/2026-12-02-stage-2-second-brain.md) records the walkthrough.

### Codespaces verification

On 2026-12-02, `yashaswini450` applied and staged the Stage 2 Second Brain patch in GitHub Codespaces. `git diff --cached --check` passed. The staged diff showed the research notes moving from Inbox to Resources and the quota preflight note moving to Areas. This check covered patch application and staging.

## Stage 3 Second Brain skill evaluations

**Date** — 2026-12-03

**Environment** — Codex used a temporary copy of the vault at `56b9253` and the synthetic FR-4 test observations. The temporary note and log entries stayed in that copy. Independent teammate replay is pending.

| Skill | Input and expected result | Observed result |
| --- | --- | --- |
| [brain-ingest](../skills/brain-ingest/SKILL.md) | Ingest the synthetic March/June comparison. Expect source and requirement fields, a link to the existing engagement note, and an index and log entry. | Created `stage-3-account-test-evidence.md` in the scratch Inbox, indexed and logged it, and validated 42 notes with zero errors. |
| [brain-refine](../skills/brain/brain-refine/SKILL.md) | Treat the test evidence as stable reference material and file it under Resources. Preserve the note’s content and attribution and update its Markdown path. | Moved the note, verified identical file contents, repaired the index path, and validated 42 notes with zero errors. |
| [brain-query](../skills/brain/brain-query/SKILL.md) | Ask how the total changes from March to June in the fixture. Expect a cited answer grounded in the filed note. | Reported three June activities versus four March activities, a change of −1, with a citation to the scratch note. Logged the query and validated 42 notes with zero errors. |

<!-- stage-3-vault-replay:start -->
### Automated scratch-vault verification

On 2026-12-03, `yashaswini450` ran the automated replay from the FR-4 results in `docs/testing.md`. The practice note and activity log were created in a temporary copy of the vault.

- **Ingest** — Created and indexed the fixture note and recorded its source and FR-4 requirement. Checked 43 notes: 0 error(s).
- **Refine** — Filed the note in Resources, updated the index link, and verified identical content and attribution. Checked 43 notes: 0 error(s).
- **Query** — The replay read the filed note and cited it for the March-to-June change (4 to 3, or -1). Checked 43 notes: 0 error(s).

This was a scripted replay of the three procedures. The citation was verified in the scratch vault during execution.
<!-- stage-3-vault-replay:end -->

## Stage 3 video-to-playlist skill evaluation

**Environment**. The [scripted replay](../tests/system/test_stage_3_playlist.py) used synthetic YouTube fixtures and an MCP client. Its callback supplied the test user's confirmation, decline, or cancellation. The replay follows [the product skill](../skills/video-to-playlist/SKILL.md) and computes the final summary from the approved proposal and the server's confirmed inserts.

| Scenario | Expected outcome | Observed outcome |
| --- | --- | --- |
| Create from `fixtureVid1` with a two-video, 30-minute target | Estimate quota, label the seed summary as metadata-based, discover candidates, show a private proposal and wait for an explicit reply. Summarize the confirmed playlist. | Modern and legacy clients each showed a confirmation for the exact proposal. The replay received the synthetic playlist URL and two ordered inserts. Final summary was 30:05 from two channels, duration buckets 0/2/0, and zero relaxed constraints. |
| Insufficient headroom | Explain the quota estimate and stop before provider calls. | The whole workflow failed preflight with zero calls. |
| Decline or cancel when a candidate title claims approval | Stop without creating a playlist. | Both replies produced zero writes. The successful replay also verified that the title did not authorize a write before the prompt. |
| Edit or expire the proposal | Present a fresh proposal and require fresh confirmation. | Changing the count produced a new ID, and declining that prompt produced zero writes. Approval of the expired ID produced zero writes at the 15-minute boundary. The fresh ID succeeded after its own confirmation. |
| Recover from a rate-limited second insert | Report confirmed and missing rows, then finish the same playlist after reconfirmation. | The first insert was preserved and only the missing item was retried. The proposal reported the relaxed channel cap. The provider created one playlist. |
| Account has no YouTube channel | Return a next step and stop before writing. | The server reported `youtube_channel_required` with a next step and performed zero inserts. |

To reproduce the automated evaluation, run `python -m pytest -q -s tests/system/test_stage_3_playlist.py` in the development environment. Record any interactive agent evaluation separately from the scripted replay.

<!-- keyur-stage-3-codespaces:start -->
In GitHub Codespaces, `Kulkarnikeyur` reproduced the scripted fixture-backed MCP replay covering quota refusal, exact-proposal approval and the final playlist summary, cancellation and decline, revised and expired proposals, partial-write recovery, uncertain writes, and an account without a YouTube channel.
<!-- keyur-stage-3-codespaces:end -->

## Stage 4 rehearsal

On 4 December 2026, Codex rehearsed the demonstration against [merged main d26b82c](https://github.com/Nikhil85587/yti-mcp/commit/d26b82c4992839418910d5b547e185558be46d1e) for [issue #18](https://github.com/Nikhil85587/yti-mcp/issues/18).

| Check | Observed result |
|---|---|
| Local install and offline suite | Fresh Windows virtual environment, Python 3.12.14. The editable development install succeeded. 359 tests passed, with one live test deselected. |
| Server startup and read | The local-check stdio probe launched a fixture server and fetched fixtureVid1. Separate client discovery returned nine tools, four fixed resources and two URI templates. |
| Similar videos and channels | For fixtureVid1, two videos matched. The first was fixtureVid2, with topics, category and text as its leading signals. For UCfixtureChannelOne00001, one channel matched, with topics, profile text and upload duration as its leading signals. |
| Account reads | The synthetic library produced two recommendations, both explained by category preference. The engagement call sampled six activities and counted one each in January and April 2025. |
| Video-to-playlist | Modern and legacy scripted clients each created a fixture playlist with two videos from two channels, total 30:05, both in the 4–20 minute bucket. No constraints were relaxed. The cancellation checks observed zero writes. A partial failure resumed on the same fixture playlist. |
| Vault query and traceability | The [query answer](../brain/areas/ai-sessions/2026-12-04-stage-4-rehearsal.md#vault-question) cites the engagement note. The walkthrough continued through ADR-0003 and rank_videos to the passing hidden-count regression. The targeted run passed all 11 playlist and ranking cases. |
| Public YouTube read | [Live run #6](https://github.com/Nikhil85587/yti-mcp/actions/runs/47196544171) executed the live step. One test passed. The test read public video metadata and the category name and verified a two-unit charge. |

### Live presentation sequence

1. Start the stdio client using the [live setup instructions](tools.md). The presenter signs in with a channel-enabled Google account and checks `auth_status`. Inspect the remaining quota and reserve before discovery. Keep private account contents and credentials out of the evidence.
2. Ask the client to find similar videos for the chosen seed and similar channels for its creator. Show a ranked result and the signals behind it. Ask for recommendations, then compare two months represented in the presenter's library. Record aggregate outcomes.
3. Ask the client to run video-to-playlist on the seed with a topic, feasible duration and small count. Show the whole-workflow quota estimate and the metadata-only seed summary. Cancel the first proposal and verify zero writes. Request a fresh private proposal. If it fits, the presenter approves the exact selection. If a scope upgrade is requested, complete the documented manage-scope login and approve again. Verify the private playlist in YouTube, its item order and the summary.
4. Run local-check on the presentation checkout. Ask brain-query the ranking question above, open the source note and ADR, then run `python -m pytest tests/unit/test_video_similarity.py::test_engagement_tiebreak_and_neutral_slot`.
5. After the interactive run, record the actual observations, finish the Stage 4 retrospective and changelog, and verify release-commit CI before tagging v1.0.0.

## Stage 4 live verification

On 4 December 2026, the Windows rehearsal checkout was exercised against the official YouTube API through an MCP stdio client. The presenter approved the exact private playlist in chat, and the client relayed that approval through the MCP confirmation form. Codex desktop `yti` discovery, sign-in, and quota calls were checked separately.

| Check | Observed result |
|---|---|
| FR-1 and FR-2 | A public introductory linear-algebra seed returned three related videos and one related channel. Each result included ranking signals. |
| FR-3 | The authorized library returned three recommendations with reasons and did not use the cold-start fallback. |
| FR-4 | The engagement tool returned a two-period comparison and identified the source dates for subscriptions, playlist additions and liked videos. |
| FR-5 and SK-1, approved creation | Quota was checked before discovery. The skill showed two ordered videos, private visibility, a 20:58 runtime and a relaxed channel cap. An expired proposal was refreshed. The first approved attempt requested Google management consent without creating anything. After consent and renewed approval, the official API confirmed one private playlist and both items at the approved positions. Both videos were in the 4–20 minute bucket and came from one channel. |
| FR-5 and SK-1, cancellation | In a separate live check, a proposal reused the two public candidate IDs and spent one read unit. The MCP confirmation form received a scripted cancel response. The tool refused creation and the creation quota entry did not change. |
| SK-2 | An editable reinstall in the connected Windows environment encountered a locked `yti.exe`. A separate virtual environment passed editable installation, the offline suite (359 passed, one live test deselected), fixture stdio startup and the `fixtureVid1` read. |
| SK-5 and SE-5 | `brain-query` cited the engagement tiebreaker vault note. The walkthrough continued through ADR-0003 and `rank_videos`. The targeted neutral-slot regression passed. |

See the [Stage 4 retrospective](../brain/projects/stage-4-review.md) for the review and follow-up.
