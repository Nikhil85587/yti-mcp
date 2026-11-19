---
name: brain-refine
description: Organise the second brain. Use when the inbox has notes to file, when notes duplicate each other, or when links are broken; moves notes into PARA folders, merges duplicates, fixes wikilinks and links notes to requirement IDs, issues and PRs (SK-4).
---

# brain-refine

Status: draft (Stage 2 deliverable). Distilled from [[sdlc-requirements]] and [[README]].

## Steps
1. List notes in `brain/inbox/` and run `python scripts/validate_brain.py`.
2. For each inbox note, propose a PARA folder (projects / areas / resources / archive) and a reason. Wait for the user to confirm before moving anything.
3. Find likely duplicates (same topic or source). Propose a merge that keeps both authors in the frontmatter.
4. Fix broken [[wikilinks]]. Add links to related notes and requirement IDs.
5. Update [[index]] for any new or moved note.
6. Append a line to [[log]] and validate again.
