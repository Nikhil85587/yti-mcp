# Development plan and task breakdown (SE-4)

Each task is a GitHub Issue under its stage milestone. Owners are assigned in the issue.

## Stage 1: Requirements  (milestone `Stage 1 - Requirements`, tag `v0.1.0`)
- [x] SRS v0.4 (FR, NFR, SK)
- [x] Repository, CI skeleton, AGENTS.md, brain vault
- [ ] 10+ research notes via `brain-ingest` (each member adds some)
- [x] Stage 1 review note (SB-2) — `brain/projects/stage-1-review.md`
- [x] Stage 1 `brain-ingest` skill evaluation (TQ-7) — `docs/skill-evaluations.md`

## Stage 2: Design  (`v0.2.0`)
- Architecture and design docs: component, sequence and ER diagrams (SE-2)
- ADRs: similarity scoring weights (FR-1.4), caching and retention (NFR-8), confirmation gate (FR-5.7), OAuth token storage (CON-7)
- `brain-refine` and `brain-query` skills (SK-4, SK-5)
- First `local-check` skill (SK-2)
- Live provider and SQLite cache and ledger foundations

## Stage 3: Implementation, testing and CI  (`v0.3.0`)
- FR-8 → FR-1 → FR-2 → FR-5 → FR-6 → FR-3 → FR-4 (each: service, tool, unit, integration and system tests)
- FR-7 persistent ledger and reserve
- Negative tests (TQ-4) and security tests (SEC-1 to SEC-5)
- `video-to-playlist` skill with evaluations (SK-1, TQ-7)
- Defect log with regression tests (TQ-8). Stage review notes.

## Stage 4: Review  (`v1.0.0`)
- Live demo of FR-1 to FR-5 in a client. Run video-to-playlist, local-check and brain-query live.
- Trace one requirement from brain note → ADR → code → test
- Final release tag and changelog
