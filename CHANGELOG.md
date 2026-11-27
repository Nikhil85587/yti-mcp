# Changelog

All notable changes are recorded here. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versioning: [SemVer](https://semver.org/).

## [Unreleased]

### Added
- MCP server over stdio (MCP SDK 2.x) registering all nine SRS tools with descriptions and read-only/write hints. Feature tools that have not landed validate their input and return `not_implemented` with the issue number.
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
