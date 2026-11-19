# ADR-0001: Record architecture decisions

- **Status:** accepted
- **Date:** 2026-11-19
- **Deciders:** project team
- **Requirements:** SE-3, SB-3
- **Brain notes cited (SB-3):** `brain/resources/sdlc-requirements.md`

## Context
The SDLC requires significant decisions to be recorded as ADRs in `docs/adr/`, citing brain notes, and traceable from requirement to code and test.

## Decision
We use lightweight ADRs (Michael Nygard format) numbered `NNNN-kebab-title.md` and copied from `0000-template.md`. Each ADR lists the requirement IDs it serves and cites at least one distilled brain note. ADRs are never edited after acceptance except to change status. A new ADR supersedes an old one.

## Consequences
Reviewers can follow brain note → ADR → code → test in Stage 4. `brain-query` can draft ADRs from the vault.
