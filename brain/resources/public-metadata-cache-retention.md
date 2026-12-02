---
type: research
created: 2026-12-02
tags: [cache, youtube-api, retention]
source: "docs/srs/SRS.docx §§4.7, 5.4 and 6.2.2"
requirements: [FR-7, NFR-4, NFR-8, CON-2]
---

# Public metadata cache and retention

- Repeated public lookups can use cached metadata to reduce quota use. Under FR-7, an actual upstream call still needs quota enforcement, including a refresh after an expired cached entry. See [[youtube-api-quota]].
- NFR-8 caps metadata retention at 30 days. A shorter TTL limits how long stale titles or visibility information can persist. A successful upstream refresh starts a new TTL.
- The SRS gives OAuth credentials and playlist proposals different lifecycles. Keep the public cache separate from credentials and private library responses, and give it a purge path that preserves the quota ledger.
- Worked example for [#7](https://github.com/Nikhil85587/yti-mcp/issues/7). With a proposed 24-hour TTL, repeated lookups of the same public video within the window can reuse the stored result. A lookup after expiry must obtain fresh metadata through the provider and account for the API request.

The 24-hour public-cache TTL is a proposal in [ADR-0006](../../docs/adr/0006-cache-retention.md). Review it alongside the current 24-hour per-process category cache and the requirement for cleanup after periods of inactivity. This note was drafted with Codex assistance for technical review.

Related: [[project-statement]], [[quota-preflight-rejection]].
