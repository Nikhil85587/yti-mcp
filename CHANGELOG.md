# Changelog

All notable changes are recorded here. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versioning: [SemVer](https://semver.org/).

## [Unreleased]

## [1.0.0] - 2026-12-04

- Completed live MCP verification of video and channel discovery, personalized recommendations, engagement comparisons, and approval-gated private playlist creation.
- Verified that cancelling the live confirmation makes no YouTube writes and that an approved playlist preserves private visibility and the reviewed video order.
- Recorded Windows `local-check` results, the `brain-query` evaluation, and the FR-1.10 walkthrough from a vault note to a passing regression test. See the [Stage 4 evaluation](docs/skill-evaluations.md#stage-4-live-verification) and [retrospective](brain/projects/stage-4-review.md).

## [0.3.0] - 2026-12-03

- Exposed public video and channel resources, signed-in library resources and the local quota resource over MCP. Added fixture-backed discovery, read, access and budget checks.
- Added opt-in SQLite caching for public metadata, expiry and offline pruning.
- Verified FR-1 through FR-8 across fixtures and recorded three-platform CI and a separately budgeted public API smoke run.
- Fixed recommendation discovery, OAuth sign-out and playlist confirmation and recovery edge cases. See the [defect log](docs/defects.md), [skill evaluations](docs/skill-evaluations.md) and [stage retrospective](brain/projects/stage-3-review.md).

## [0.2.0] - 2026-12-02

### Added
- [Stage 2 design](docs/design.md) with architecture, playlist sequence and logical data diagrams, plus ADRs for ranking, confirmation, OAuth storage and cache retention.
- Stage 2 [skill evaluations](docs/skill-evaluations.md) and [vault retrospective](brain/projects/stage-2-review.md).
- Fixture-only MCP stdio smoke checks on Windows, Linux and macOS in GitHub Actions.
- MCP server over stdio (MCP SDK 2.x) registering all nine SRS tools with descriptions and read-only/write hints.
- Shared interface contract (`docs/interfaces.md`): response envelope, error codes, data models (`Video`, `Channel`, `PlaylistItem`, `Subscription`, `PlaylistConstraints`, …), provider interface.
- `YouTubeProvider` interface (SE-6), with two providers:
  - `LiveProvider`: httpx, 10 s timeout, API key sent in a header, batching, bounded paging, error mapping. Rate limits are retried with backoff; writes are never retried after a timeout or 5xx.
  - `FixtureProvider`: request counting, failure injection, contained file access.
- Quota management (FR-7):
  - published unit costs and per-tool plans;
  - a pre-flight check before any API call, where reads must fit outside the playlist reserve;
  - an atomic budget check on every request, safe across threads and processes;
  - an append-only SQLite ledger keyed by Pacific-Time day;
  - local blocking after Google reports `quotaExceeded`;
  - `get_quota_status` with read and write estimates.
- `get_video_details` (FR-8) with chapter parsing, category names, live-stream warnings and metadata-only labelling.
- `yti serve | quota | purge` CLI:
  - `quota` always reads the persistent ledger.
  - `purge` deletes only the cache files it owns, and keeps the ledger (SRS §6.2.2).
- Settings validation: share ≤ 10,000 (CON-2), reserve ≤ share, 2-letter region.
- Synthetic fixtures, including a private video, a Short, missing tags, a hidden like count, a live stream and a prompt-injection title (SEC-4).
- Unit, integration (mocked HTTP) and MCP system tests.

### Changed
- Filed 16 vault notes into PARA, updated their links, and grouped `brain-refine` and `brain-query` under `skills/brain/`.
- Added `tzdata` as a dependency so the Pacific-Time quota day works on Windows.

### Fixed
- `.env.example` said to copy it to `.env`, but `.env` files are not loaded. It now explains how to set the variables.

## [0.1.0] - 2026-11-22

### Added
- Repository setup (Stage 1): Python package skeleton, test folders, `pyproject.toml`.
- CI: lint, type check, tests on Linux/Windows/macOS, SKILL.md and brain validation, secret scanning. Scheduled live-test workflow.
- Second brain vault (PARA, index, log, schema), distilled notes, and 16 research notes ingested via `brain-ingest` (`SK-3`, `SB-6`).
- Agent Skill folders: video-to-playlist, local-check, brain-ingest, brain-refine, brain-query.
- Stage 1 `brain-ingest` skill evaluation (`docs/skill-evaluations.md`, `TQ-7`) and Stage 1 retrospective note (`brain/projects/stage-1-review.md`, `SB-2`).
- SRS v0.4, AGENTS.md, CONTRIBUTING.md, ADR-0001, ADR-0002, issue and PR templates.
