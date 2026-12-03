---
type: ai-session
created: 2026-12-03
tags: [cache, youtube-api, retention]
requirements: [NFR-8, NFR-4, FR-7, SE-6]
---

# SQLite public metadata cache implementation

Codex assisted with implementing the public metadata cache for [issue #7](https://github.com/Nikhil85587/yti-mcp/issues/7) using [ADR-0006](../../../docs/adr/0006-cache-retention.md) and [[public-metadata-cache-retention]]. The tests cover persistence across provider instances, expiry, partial batch hits, quota accounting, and excluding private, unlisted, missing and OAuth-only responses from the cache.

The cache defaults to off. Its 24-hour expiry works on startup and access, and a daily `yti cache-prune` job supports cleanup while the server is stopped. The operator must configure that job before enabling persistence. `yti purge` removes the working database and preserves the quota ledger. See [[youtube-api-quota]] and the [cache setup](../../../README.md).
