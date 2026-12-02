---
type: review
created: 2026-12-02
tags: [stage-2, design, retrospective]
requirements: [SB-2, SB-7, SE-2, SE-3, SK-2, SK-4, SK-5, TQ-7]
---

# Stage 2 review — Design and Second Brain

This retrospective records the Stage 2 design and workflow evidence for SB-2 and [issue #2](https://github.com/Nikhil85587/yti-mcp/issues/2). The [design document](../../docs/design.md), [ADRs](../../docs/adr/), and [skill evaluations](../../docs/skill-evaluations.md) contain the supporting detail.

## What worked

- The design documented the MCP component boundaries, playlist creation sequence and logical data model. The caching and retention ADR made the proposed scope and retention choices explicit. See the design in [PR #45](https://github.com/Nikhil85587/yti-mcp/pull/45) and the cache proposal in [PR #44](https://github.com/Nikhil85587/yti-mcp/pull/44).
- The Second Brain pass filed 16 research notes in PARA, preserved their attribution, and repaired links. The query walkthrough used the March publication and June playlist-addition example and flagged the missing FR-4 benchmark. See [PR #46](https://github.com/Nikhil85587/yti-mcp/pull/46) and [[2026-12-02-stage-2-second-brain]].
- Clean Windows and Linux Codespaces environments each passed 243 offline tests, opened the MCP server over stdio, and retrieved `fixtureVid1`. [PR #47](https://github.com/Nikhil85587/yti-mcp/pull/47) added the fixture smoke check to CI on Windows, Linux, and macOS.

## What did not work

- The initial Windows smoke run reused a copied dependency directory and stopped at a missing `pywintypes` import. A fresh project install resolved it.
- The Codespaces patch application initially failed when applying and staging were combined. Applying the patch before staging the selected files resolved it.
- The design review identified follow-up work for persistent metadata cache cleanup, video and channel resource registration, and the mismatch between the SRS and the implementation when OAuth revocation fails.

## What to change for Stage 3

- Start local skill evaluations in fresh environments and record the commit, runtime, commands and observed results. Use the fixture CI matrix to keep platform evidence together.
- Include the test or evaluation link and the supporting vault note in the same PR as each design or implementation change.
- Track the open design discrepancies as implementation work. Add a timed fixture test report for FR-4 so future vault queries can cite measured performance.

Related notes include [[stage-1-review]], [[sdlc-requirements]], [[public-metadata-cache-retention]], and [[2026-12-02-stage-2-design]].
