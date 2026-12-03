# YTI-MCP: YouTube Video Intelligence MCP Server

[![CI](../../actions/workflows/ci.yml/badge.svg)](../../actions/workflows/ci.yml)

An [MCP](https://modelcontextprotocol.io) server that lets any MCP-compatible AI client discover, analyse and curate YouTube videos for an authorised user. It uses **objective metadata** from the official YouTube Data API v3, not engagement algorithms.

> "Build a two-hour playlist on dynamic programming, no video over 20 minutes, in English."

SE Lab project, IIIT Bangalore. Requirements: [docs/srs/SRS.docx](docs/srs/SRS.docx) (v0.4).

**Status:** The core server is in place: all tools are registered over MCP stdio, and the provider, quota ledger and error contract work. FR-1 through FR-8 have tool implementations. See the tool reference for access requirements and configuration.

## Features

| ID | Feature | MCP tool | Status |
|---|---|---|---|
| FR-1 | Similar videos | `find_similar_videos` | available |
| FR-2 | Similar channels | `find_similar_channels` | available |
| FR-3 | Recommendations | `recommend_videos` | available |
| FR-4 | Engagement analysis | `analyse_engagement` | available |
| FR-5 | Playlist creation (with confirmation) | `build_playlist_proposal`, `create_playlist` | available |
| FR-6 | Sign-in and account status | `auth_status` | available |
| FR-7 | Quota management | `get_quota_status` | available |
| FR-8 | Video summary data | `get_video_details` | available |

## Development setup

When using an AI assistant, open the repository root and follow [AGENTS.md](AGENTS.md). The whole [Context folder](Context/) is shared background for every task, including work in the Obsidian vault. For assistants without repository instruction support, attach the instructions and all context documents to the session.

Requires Python 3.11 or later.

```bash
git clone https://github.com/Nikhil85587/yti-mcp.git
cd yti-mcp
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
pytest                    # offline: fixtures only, never the live API
yti serve                 # start the MCP server on stdio
yti quota                 # today's quota usage
```

### Connect an MCP client

Point any MCP client that supports stdio servers at the `yti` command. A typical `mcpServers` entry:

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

On Windows the command is `<path-to-repo>\.venv\Scripts\yti.exe`. To use real YouTube data, set `YTI_PROVIDER=live` and `YTI_API_KEY` in the client's `env`. Never commit them.

### Configuration

Settings come from real environment variables (see [.env.example](.env.example)); `.env` files are not loaded. Set them in your MCP client's `env` block or in your shell. Invalid values stop the server with a clear message. **Never commit real keys or tokens.**

| Variable | Default | Meaning |
|---|---|---|
| `YTI_PROVIDER` | `fixture` | `fixture` (offline test data) or `live` (YouTube Data API v3) |
| `YTI_API_KEY` | none | API key for public data (live provider only) |
| `YTI_DAILY_SHARE` | `2000` | This installation's share of the 10,000-unit daily quota, at most 10000 (CON-2) |
| `YTI_PLAYLIST_RESERVE` | `1000` | Units kept back for playlist creation, at most the share (FR-7.4) |
| `YTI_REGION` | `IN` | 2-letter country code for category names |
| `YTI_DATA_DIR` | `~/.yti-mcp` | Quota ledger and cache. `yti purge` deletes the cache and keeps the ledger. |
| `YTI_PLAYLIST_TOLERANCE` | `0.10` | Allowed proportional difference from the requested playlist duration (0–1) |
| `YTI_CLIENT_APPROVES_WRITES` | unset | Set to `1` only when the MCP client enforces per-call human approval for playlist writes |
| `YTI_PERSISTENT_CACHE` | `0` | Set to `1` to cache public video and channel metadata in live API-key mode |

Enable persistent metadata caching only on an installation that runs `yti cache-prune` daily
against the same `YTI_DATA_DIR`, including when the MCP server is stopped. Run the cleanup from a
system scheduler and keep the default `0` on devices that may be offline for extended periods.
Entries expire after 24 hours. The server prunes them at startup and on reads. `yti purge` removes
the working database and preserves the quota ledger. If you stop scheduling cleanup, purge the
working database before leaving the installation inactive.

## Repository layout

```
src/yti_mcp/      server.py (MCP wiring), tools/, providers/ (SE-6), quota.py, models.py, errors.py
tests/            unit/ integration/ system/ + fixtures/
skills/           Agent Skills: video-to-playlist, local-check, brain-ingest/refine/query
brain/            second brain (Obsidian vault, PARA)
docs/             SRS, ADRs, tool docs, development plan, traceability matrix
scripts/          CI validators for SKILL.md files and brain notes
```

## Documentation

- [AGENTS.md](AGENTS.md): rules for AI coding agents and humans working in this repo
- [CONTRIBUTING.md](CONTRIBUTING.md): branching strategy, PRs, reviews
- [docs/interfaces.md](docs/interfaces.md): shared contracts (envelope, error codes, models, provider)
- [docs/tools.md](docs/tools.md): MCP tool reference
- [docs/adr/](docs/adr/): architecture decision records
- Second Brain workflows: [refine](skills/brain/brain-refine/SKILL.md) and [query](skills/brain/brain-query/SKILL.md)
- [docs/development-plan.md](docs/development-plan.md) · [docs/traceability.md](docs/traceability.md)

## Team

Hanish · Yashaswini · Keyur · Nikhil

## License

[MIT](LICENSE)
