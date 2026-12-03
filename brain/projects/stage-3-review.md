---
type: review
created: 2026-12-03
tags: [stage-3, testing, retrospective]
requirements: [SB-2, SE-5, TQ-4, TQ-5, TQ-7, TQ-8, SK-1, NFR-6]
---

# Stage 3 review

This review covers test evidence through [commit 0002d3f](https://github.com/Nikhil85587/yti-mcp/commit/0002d3f64a42fc51e2e8485a0a25886cfa7fd249). See the [test report](../../docs/testing.md), [defect log](../../docs/defects.md), and [traceability matrix](../../docs/traceability.md).

## What worked

- The fixture suite exercises FR-1 through FR-5 across unit, integration, and MCP system tests. The local verification passed 344 offline tests. [CI run #93](https://github.com/Nikhil85587/yti-mcp/actions/runs/47158812542) passed on Linux, Windows, and Intel macOS.
- The [video-to-playlist evaluation](../../docs/skill-evaluations.md#stage-3-video-to-playlist-skill-evaluation) recorded the fixture workflow from quota preflight through the final playlist summary. It also checked cancellation, expiry, reconfirmation, and recovery on the same playlist. The [Second Brain evaluation](../../docs/skill-evaluations.md#stage-3-second-brain-skill-evaluations) recorded ingest, refine, and query in a scratch vault.
- The separate [live API run #5](https://github.com/Nikhil85587/yti-mcp/actions/runs/47134326281) retrieved a public video and its category and verified the two-unit quota charge.

## What did not work

- The macOS ARM job was cancelled before a runner picked it up. [PR #57](https://github.com/Nikhil85587/yti-mcp/pull/57) switched the matrix to the Intel runner.
- A green workflow originally hid a skipped live test. After the key was set, the test failed on a warning-free response. [PR #56](https://github.com/Nikhil85587/yti-mcp/pull/56) corrected the assertion and linked the passing run.
- The fixture runs exposed regressions in recommendation discovery, OAuth sign-out, playlist confirmation, and oversized proposal IDs. The [defect log](../../docs/defects.md) links each fix to its regression evidence.

## What to change for Stage 4

- Rehearse the interactive playlist demo in an MCP client, including a real approval prompt and a cancellation. Record that separately from the scripted fixture replay.
- Check the remaining resource registration, usability, and cache-retention evidence, then run the full verification at the release commit.
- Walk through one requirement from a vault note to its design decision, implementation, and test.

Related notes include [[stage-2-review]], [[sdlc-requirements]], [[2026-12-03-stage-3-playlist-testing]], and [[2026-12-03-stage-3-security-testing]].
