---
type: readme
created: 2026-11-19
tags: [brain, schema]
---

# Brain schema

This folder is the team's second brain: an Obsidian vault. Open `brain/` as a vault in Obsidian.
Start at [[index]].

For AI-assisted vault work, open the parent repository as the assistant's workspace and read its [project instructions](../AGENTS.md) and all [shared context documents](../Context/). In Obsidian, continue to open this folder as the vault. If an assistant only has vault access, supply the instructions and context documents to it separately.

## Folders (PARA)

| Folder | Holds |
|---|---|
| `inbox/` | New, unsorted notes. `brain-ingest` writes here. |
| `projects/` | Work with a deadline (stages, features). |
| `areas/` | Ongoing responsibilities (quota, security, AI sessions). |
| `resources/` | Reference material (API docs, specs, research). |
| `archive/` | Inactive notes. |

`index.md` is the entry point. `log.md` gets one line for every skill run (SB-7).

## Note schema (checked in CI by `scripts/validate_brain.py`)

```yaml
---
type: research        # index | log | project | area | resource | research | concept |
                      # decision | meeting | review | ai-session | readme
created: 2026-11-19   # YYYY-MM-DD
tags: [youtube-api, quota]
source: https://...   # optional: where the material came from
author: <your-github-handle>   # optional but recommended (SB-6)
requirements: [FR-1, CON-2]    # optional: linked requirement IDs (SB-1)
---
```

## Rules

- Link notes with `[[wikilinks]]` by file name. Broken links fail CI.
- Mention requirement IDs (FR-1, NFR-3, SK-1 ...), issues (#12) and PRs in the body (SB-1).
- All changes go through a pull request, including AI-made changes (SB-5).
- Record significant AI sessions as `type: ai-session` notes in `areas/ai-sessions/`.
- No secrets, tokens or real user data in notes.
