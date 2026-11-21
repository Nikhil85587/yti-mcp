# YTI-MCP: YouTube Video Intelligence MCP Server

[![CI](../../actions/workflows/ci.yml/badge.svg)](../../actions/workflows/ci.yml)

An [MCP](https://modelcontextprotocol.io) server that lets any MCP-compatible AI client discover, analyse and curate YouTube videos for an authorised user. It uses **objective metadata** from the official YouTube Data API v3, not engagement algorithms.

> "Build a two-hour playlist on dynamic programming, no video over 20 minutes, in English."

SE Lab project, IIIT Bangalore. Requirements: [docs/srs/SRS.docx](docs/srs/SRS.docx) (v0.4).

**Status:** Stage 1 (Requirements). The repository, CI and documentation are set up. Implementation starts in later stages.

## Planned features

| ID | Feature | MCP tool |
|---|---|---|
| FR-1 | Similar videos | `find_similar_videos` |
| FR-2 | Similar channels | `find_similar_channels` |
| FR-3 | Recommendations | `recommend_videos` |
| FR-4 | Engagement analysis | `analyse_engagement` |
| FR-5 | Playlist creation (with confirmation) | `build_playlist_proposal`, `create_playlist` |
| FR-6 | Sign-in and account status | `auth_status` |
| FR-7 | Quota management | `get_quota_status` |
| FR-8 | Video summary data | `get_video_details` |

## Development setup

When using an AI assistant, open the repository root and follow [AGENTS.md](AGENTS.md). The whole [Context folder](Context/) is shared background for every task, including work in the Obsidian vault. For assistants without repository instruction support, attach the instructions and all context documents to the session.

Requires Python 3.11 or later.

```bash
git clone https://github.com/Nikhil85587/yti-mcp.git
cd yti-mcp
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

Configuration will come from environment variables (see [.env.example](.env.example)). **Never commit real keys or tokens.**

## Repository layout

```
src/yti_mcp/      server package (to be implemented)
tests/            unit/ integration/ system/ + fixtures/
skills/           Agent Skills: video-to-playlist, local-check, brain-ingest/refine/query
brain/            second brain (Obsidian vault, PARA)
docs/             SRS, ADRs, tool docs, development plan, traceability matrix
scripts/          CI validators for SKILL.md files and brain notes
```

## Documentation

- [AGENTS.md](AGENTS.md): rules for AI coding agents and humans working in this repo
- [CONTRIBUTING.md](CONTRIBUTING.md): branching strategy, PRs, reviews
- [docs/tools.md](docs/tools.md): planned MCP tools
- [docs/adr/](docs/adr/): architecture decision records
- [docs/development-plan.md](docs/development-plan.md) · [docs/traceability.md](docs/traceability.md)

## Team

Hanish · Yashaswini · Keyur · Nikhil

## License

[MIT](LICENSE)
