# Contributing

## Branching strategy (GitHub Flow)

- `main` is always releasable and protected. Nobody pushes to it directly.
- Create one short-lived branch per issue, from `main`:

  | Prefix | Use |
  |---|---|
  | `feat/<issue>-<slug>` | new feature, e.g. `feat/12-similar-videos` |
  | `fix/<issue>-<slug>` | bug fix (add a regression test, TQ-8) |
  | `docs/<issue>-<slug>` | SRS, ADRs, design docs |
  | `brain/<slug>` | brain notes (SB-5) |
  | `skill/<slug>` | Agent Skills |
  | `test/`, `ci/`, `chore/` | tests, CI, maintenance |

- Rebase on `main` before review. Squash-merge once CI passes and **at least one teammate approves**.
- Delete the branch after merging.

## Commits

Use [Conventional Commits](https://www.conventionalcommits.org/) and reference the issue:

```
feat(fr-1): score candidates with TF-IDF cosine similarity (#12)
```

Commit small and often. Every member's contribution must be visible in the history (SB-6).

## Issues

All work and defects are tracked as GitHub Issues. Use the templates. Label with the requirement (`FR-1` …), the type, and the stage milestone.

## Pull requests

- Fill in the PR template: linked issue, requirement IDs, tests, AI usage.
- If an AI assistant wrote part of the change, say so. The reviewer must read it as carefully as human code.
- Update `docs/traceability.md` when a PR implements or tests a requirement (SE-5).

## Releases

Each stage ends with a tag (`v0.1.0` = Stage 1, `v0.2.0` = Stage 2, …) and a `CHANGELOG.md` entry.
