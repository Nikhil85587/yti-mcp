# ADR-0002: Python MCP SDK over stdio, with a provider interface for YouTube

- **Status:** accepted
- **Date:** 2026-11-19
- **Deciders:** project team
- **Requirements:** SE-6, TQ-5, CON-1, NFR-6, SRS §2.4, §3.4
- **Brain notes cited (SB-3):** `brain/resources/project-statement.md`, `brain/areas/youtube-api-quota.md`

## Context
The server must work with any MCP-compatible client, run on Windows, macOS and Linux (NFR-6), and be testable in CI without the live API (TQ-5). The live API has a tight shared quota (CON-2).

## Decision
- **Runtime:** Python 3.11+ with the official MCP Python SDK 2.x (`MCPServer`, formerly `FastMCP`), pinned to `>=2.3,<3`.
- **Transport:** stdio only (SRS v0.3). Every major client supports it, and no network port is exposed.
- **Provider interface:** every YouTube call goes through a `YouTubeProvider` protocol (planned for `src/yti_mcp/providers/`). `LiveProvider` calls the Data API v3. `FixtureProvider` serves recorded JSON. The provider is selected with `YTI_PROVIDER`.
- **Storage:** SQLite (WAL) for the cache, quota ledger, proposals and audit log. OAuth tokens go in the OS keyring.

## Alternatives considered
- *TypeScript SDK*: also official, but the team is stronger in Python, and the similarity work (TF-IDF) is simpler there.
- *HTTP/SSE transport*: needs auth for the transport itself and exposes a port. Not needed for a single-user local server.
- *Mocking HTTP directly in tests*: couples tests to request shapes and makes services harder to test in isolation.

## Consequences
Services and tests stay independent of the network. Adding the live provider is a contained task. Quota checks sit in one place, around provider calls.
