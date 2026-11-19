# YTI-MCP: YouTube Video Intelligence MCP Server

[![CI](../../actions/workflows/ci.yml/badge.svg)](../../actions/workflows/ci.yml)

An [MCP](https://modelcontextprotocol.io) server that lets any MCP-compatible AI client discover, analyse and curate YouTube videos for an authorised user. It uses **objective metadata** from the official YouTube Data API v3, not engagement algorithms.

> "Build a two-hour playlist on dynamic programming, no video over 20 minutes, in English."

SE Lab project, IIIT Bangalore. Requirements: [docs/srs/SRS.docx](docs/srs/SRS.docx) (v0.4).

## Features

| ID | Feature | MCP tool | Status |
|---|---|---|---|
| FR-1 | Similar videos | `find_similar_videos` | planned |
| FR-2 | Similar channels | `find_similar_channels` | planned |
| FR-3 | Recommendations | `recommend_videos` | planned |
| FR-4 | Engagement analysis | `analyse_engagement` | planned |
| FR-5 | Playlist creation (with confirmation) | `build_playlist_proposal`, `create_playlist` | planned |
| FR-6 | Sign-in and account status | `auth_status` | planned |
| FR-7 | Quota management | `get_quota_status` | skeleton |
| FR-8 | Video summary data | `get_video_details` | skeleton (fixtures) |

## Quick start

Requires Python 3.11 or later.

```bash
git clone <this repo>
cd yti-mcp
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
pytest                    # runs against fixtures; never calls the live API
yti serve                 # start the MCP server on stdio
```

### Connect an MCP client

Example client config (Claude Desktop / Claude Code `mcpServers` format):

```json
{
  "mcpServers": {
    "yti": {
      "command": "<path-to-repo>/.venv/bin/yti",
      "args": ["serve"],
      "env": { "YTI_PROVIDER": "fixture" }
    }
  }
}
```

### Configuration

Settings come from environment variables. See [.env.example](.env.example). **Never commit real keys or tokens.**

| Variable | Default | Meaning |
|---|---|---|
| `YTI_PROVIDER` | `fixture` | `fixture` (offline) or `live` |
| `YTI_DAILY_SHARE` | `2000` | This installation's quota share (CON-2) |
| `YTI_PLAYLIST_RESERVE` | `1000` | Units reserved for playlist creation (FR-7.4) |
| `YTI_REGION` | `IN` | Region for category names |

## Repository layout

```
src/yti_mcp/      server, CLI, providers (SE-6), parsing, quota
tests/            unit/ integration/ system/ + fixtures/ (TQ-1..TQ-6)
skills/           Agent Skills: video-to-playlist, local-check, brain-ingest/refine/query
brain/            second brain (Obsidian vault, PARA)
docs/             SRS, ADRs, tool docs, development plan, traceability matrix
scripts/          CI validators for SKILL.md files and brain notes
```

## Documentation

- [AGENTS.md](AGENTS.md): rules for AI coding agents (and humans) working in this repo
- [CONTRIBUTING.md](CONTRIBUTING.md): branching strategy, PRs, reviews
- [docs/tools.md](docs/tools.md): MCP tool reference
- [docs/adr/](docs/adr/): architecture decision records
- [docs/development-plan.md](docs/development-plan.md) · [docs/traceability.md](docs/traceability.md)

## Team

Hanish · Yashaswini · Keyur · Nikhil

## License

[MIT](LICENSE)
