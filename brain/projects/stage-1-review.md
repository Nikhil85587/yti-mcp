---
type: review
created: 2026-11-21
tags: [stage-1, review, retrospective]
source: "brain/projects/stage-1-requirements.md"
author: yashaswini450
requirements: [SB-2, SB-6, SE-1, SK-3, TQ-7]
---

# Stage 1 review: Requirements and Second Brain setup

Stage 1 retrospective required by **SB-2** (`docs/srs/SRS.docx` §6.1.5 and `Context/SDLC_and_Workflow.pdf` §1), tracked under [issue #2](https://github.com/Nikhil85587/yti-mcp/issues/2).

## What worked

- **Frozen requirements and tool contracts (`SE-1`, `SE-7`):** Completing `docs/srs/SRS.docx` (v0.4) alongside [`docs/tools.md`](../../docs/tools.md) early gave Team A (YouTube Intelligence, `FR-1` to `FR-4`) and Team B (MCP, OAuth, Quota and Playlists, `FR-5` to `FR-8`) explicit inputs, outputs, error envelopes and quota rules before writing feature code.
- **Automated Second Brain and Skill validation in CI (`SB-7`, `SK-3`):** Running `scripts/validate_brain.py` and `scripts/validate_skills.py` locally and in GitHub Actions immediately caught YAML frontmatter schema issues and broken `[[wikilinks]]`.
- **Requirement-driven research notes (`SB-1`, `SK-3`):** Framing each `brain/inbox/` note around a concrete engineering question from the SRS (with worked examples, test expectations and issue links) made the vault directly useful for writing unit and negative test cases (`TQ-1`, `TQ-4`, `TQ-6`).
- **Clear sub-team division:** Splitting ownership into `A1`, `A2`, `B1` and `B2` in the team execution plan (`Context/YouTube_MCP_Team_Plan_with_Second_Brain.pdf`) clarified which SRS sections and research questions each teammate owns.

## What did not work

- **Starter notes initially landed under a single commit author (`SB-6`):** The initial 10 starter research notes in PR #22 were committed together during vault setup under one teammate's handle, which met the 10-note count (`SK-3`) but left individual authorship (`SB-6`) incomplete until each member authored and committed their own deep-dive notes on individual branches.
- **Minor revision-table drift between `Context/SRS.docx` and `docs/srs/SRS.docx`:** The shared `Context/SRS.docx` copy had a slightly shorter revision-history table text for v0.2/v0.3 than `docs/srs/SRS.docx`, although all functional, non-functional and skill clauses matched.
- **`brain-ingest` did not explicitly remind authors to update `docs/traceability.md` (`SE-5`):** While `brain-ingest` enforces updating `brain/log.md` and `scripts/validate_brain.py`, linking new notes in `brain/index.md` and `docs/traceability.md` required manual cross-checking against `CONTRIBUTING.md`.

## What to change for Stage 2

- **One feature branch and PR per member task from the start (`SB-5`, `SB-6`):** Every teammate will author their Stage 2 ADRs, design diagrams, skills (`brain-refine`, `brain-query`, `local-check`) and mock-backed module tests on their own issue branch (`docs/<issue>-<slug>`, `brain/<slug>`, `feat/<issue>-<slug>`) so Git history reflects roughly 25% meaningful commits per member.
- **Run `brain-refine` (`SK-4`) early in Stage 2:** Move the accumulated `brain/inbox/` research notes into permanent PARA folders (`brain/resources/` or `brain/areas/`), merge any overlapping notes while preserving all authors in YAML frontmatter, and link every Stage 2 ADR (`SE-3`) to at least one distilled note (`SB-3`).
- **Keep `docs/srs/SRS.docx` as the single authoritative SRS:** Always verify requirement citations against `docs/srs/SRS.docx` and update `docs/traceability.md` and `docs/skill-evaluations.md` (`TQ-7`) in the same PR as the deliverable.

Related: [[stage-1-requirements]] · [[sdlc-requirements]] · [[project-statement]] · [[recommendation-channel-cap-and-cold-start]] · [[engagement-period-comparison-and-buckets]]
