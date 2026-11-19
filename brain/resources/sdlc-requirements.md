---
type: resource
created: 2026-11-19
tags: [sdlc, process]
source: docs/references/sdlc-and-workflow.pdf
requirements: [SB-1, SB-2, SB-3, SB-4, SB-5, SB-6, SE-1, SE-2, SE-3, SE-4, SE-5, SE-6, SE-7, TQ-7, TQ-8]
---

# SDLC and workflow (distilled)

## Second brain
PARA layout, with `index.md` and `log.md`. Skills: `brain-ingest`, `brain-refine`, `brain-query`.
SB-1 wikilinks to notes, requirement IDs, issues and PRs · SB-2 review note per stage · SB-3 every ADR and skill cites a distilled note ·
SB-4 AGENTS.md · SB-5 brain changes via PR · SB-6 every member authors notes.

## Software engineering
SE-1 SRS (FR/NFR/SK) · SE-2 architecture docs plus UML/ER · SE-3 ADRs in `docs/adr/` · SE-4 development plan ·
SE-5 traceability matrix (requirement → issue → PR → test → skill → note) · SE-6 provider interface · SE-7 user and API docs.

## GitHub
Incremental commits from every member · documented branching · Issues for all work · PRs with at least 1 review · release tags and changelog.
CI on every PR: build, lint, tests, secret scanning, SKILL.md validation, brain-note validation.

## Stages
1. **Requirements**: SRS, vault, at least 10 research notes via brain-ingest, AGENTS.md, repo and CI skeleton → [[stage-1-requirements]]
2. **Design**: architecture docs, diagrams, brain-refine and brain-query, first local-check
3. **Testing and CI**: CI plan and results, video-to-playlist with test results, defect log with regression tests, stage review notes
4. **Review**: live demo, run the skills live, trace a requirement from note to ADR, code and test, final tag

## AI policy
Humans review every AI change · everyone can explain merged work · record AI sessions · never paste secrets into AI tools.

Related: [[project-statement]]
