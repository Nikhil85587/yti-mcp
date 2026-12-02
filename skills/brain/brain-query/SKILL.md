---
name: brain-query
description: Answer questions from the team's second brain with citations, or draft documents such as SRS sections and ADRs from it. Use when someone asks what the team knows or decided about a topic (SK-5).
---

# brain-query

Sources: [[sdlc-requirements]].

## Steps
1. Search `brain/` (start at [[index]]) for notes relevant to the question.
2. Answer **only** from those notes, and cite each claim with the note name as a [[wikilink]].
3. If the vault does not answer the question, say so plainly and suggest a `brain-ingest` source.
4. When drafting an ADR, use `docs/adr/0000-template.md` and cite at least one distilled note (SB-3).
5. When notes disagree, identify both sources, dates and requirement IDs. Use the approved SRS for formal requirements. Label unresolved questions and link the relevant issue.
6. For each factual conclusion, cite the specific note supporting it. Return a short answer, source notes and any evidence gap. For a document draft, preserve original attributions and follow the target template.
7. Append a dated line to [[log]] recording the question and the notes used. Run `python scripts/validate_brain.py` when saving changes.
