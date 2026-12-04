---
type: review
created: 2026-12-04
tags: [stage-4, demonstration, retrospective]
requirements: [SB-2, SE-5, TQ-7, FR-1, FR-2, FR-3, FR-4, FR-5, SK-1, SK-2, SK-5]
---

# Stage 4 review

The [Stage 4 evaluation](../../docs/skill-evaluations.md#stage-4-live-verification) records the live MCP checks and engineering demonstrations for [issue #18](https://github.com/Nikhil85587/yti-mcp/issues/18). See [[sdlc-requirements]] and [[stage-3-review]].

## What worked

- The live MCP client exercised discovery, personalized recommendations and engagement analysis. The playlist workflow created one approved private playlist, and a separate live cancellation made zero writes.
- `local-check` passed all three steps in a separate Windows virtual environment. `brain-query` cited [[similar-video-engagement-tiebreaker]], which the walkthrough traced through ADR-0003, the implementation and a passing regression test.

## What failed and how we recovered

- The first playlist proposal expired. The refreshed proposal required management consent before creation, and the presenter approved it again after granting consent.
- Reinstalling in the live Windows environment hit a locked `yti.exe`. Using a second virtual environment let the install and fixture checks run with the live server still connected.
- A repeat discovery request exceeded the remaining read budget. The server refused it before making API calls. Reusing already discovered candidates limited the separate cancellation check to one read unit.

## What to change for the next demo

- Check the read budget and Google session before presenting. Reuse candidate IDs when rebuilding an unchanged playlist proposal and review each new proposal before approving it.
- Keep the live client environment separate from the environment used to demonstrate installation and fixture checks.
