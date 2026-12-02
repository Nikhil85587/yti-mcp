# ADR-0006 · Cache public metadata with explicit expiry

- **Status** — Proposed for review
- **Date** — 2026-12-02
- **Review owner** — Nikhil, Team B1
- **Requirements** — NFR-4, NFR-8, CON-2, FR-7, SE-6 and SRS §6.2.2
- **Brain note** — [Public metadata cache and retention](../../brain/resources/public-metadata-cache-retention.md)
- **Tracking** — [Provider and cache issue #7](https://github.com/Nikhil85587/yti-mcp/issues/7)

## Context

Repeated lookups consume quota and add latency. The current [application context](../../src/yti_mcp/app.py) keeps regional category names in memory for 24 hours. A persistent metadata cache would help across server restarts. The [SRS](../srs/SRS.docx) sets a 30-day ceiling for cached metadata and requires local data disposal through `yti purge`. The [quota note](../../brain/areas/youtube-api-quota.md) explains the installation share and reserved units for playlist writes.

## Proposed decision

Cache successful public video and channel lookups in the existing live-mode working SQLite database. Preserve the provider interface and make caching transparent to its callers. Start with a **24-hour TTL** from the last successful upstream response, using the entity type and canonical YouTube ID as the cache key. Keep the existing per-process category cache. Treat expired entries as misses and refresh them only after a successful upstream read. Delete expired rows on startup and cache access. Before enabling persistence, verify that the operational cleanup design also meets the retention ceiling for installations that stay inactive.

Store only the public fields used by the project and their fetch and expiry timestamps. Authenticated personal-library results, credentials, search responses, negative results and write responses stay outside this cache. Preserve request ordering and partial-result behavior when satisfying a batch from a mixture of hits and misses. Keep the feature isolated from fixture mode so CI exercises it with synthetic data and a fake upstream provider.

Keep worst-case workflow preflight in place. Cache hits consume no upstream units. Each API request on a miss still goes through the existing quota guard and is recorded at the provider boundary. The working database follows the existing `yti purge` path, while quota accounting remains in the separate ledger to preserve the day’s usage. Expired playlist proposals follow their own 15-minute lifetime.

## Alternatives considered

- **Process-local cache for all metadata.** Simpler lifecycle and fewer persistence risks. Repeated lookups after a restart still cost quota.
- **Thirty-day TTL.** More hits, with older video details and slower visibility changes. Thirty days is the SRS ceiling, and 24 hours gives the initial design room for cleanup and review.
- **Cache account and search responses.** More possible hits, with added rules for user isolation, query keys, scope changes, and removal of personal data. Initial scope is public metadata fetched by canonical ID.

## Consequences and follow-up

Validate TTL expiry using a controlled clock, mixed cache-hit batches, upstream failure behavior, quota accounting for hits and misses, and purge with the ledger preserved. Review the storage schema, data lifecycle, and operational cleanup before implementing the persistent cache. The ADR proposes a design. The current checkout implements the category cache only.
