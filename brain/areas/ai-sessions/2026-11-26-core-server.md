---
type: ai-session
created: 2026-11-26
tags: [ai-session, mcp, provider, quota]
author: Nikhil85587
requirements: [SE-6, FR-7, FR-8, TQ-3, TQ-4, TQ-6, SEC-4]
---

# AI session: core MCP server, provider and quota (B1)

**Goal:** Build the Team B1 foundation from the team plan so Team A can build against frozen contracts: tool registration, the provider interface, quota and common errors.

**What was produced:**
- `docs/interfaces.md`: envelope, error codes, models and provider contract. It is *proposed* and needs review by both teams.
- All 9 SRS tools registered over MCP stdio. `get_video_details` (FR-8) and `get_quota_status` (FR-7) work. The rest validate their input, then return `not_implemented` with their issue number.
- `LiveProvider` (mocked-HTTP tests only so far) and `FixtureProvider`, which counts requests and can inject failures.
- An append-only SQLite quota ledger keyed by Pacific day, and pre-flight rejection. Answers B1 research question 2: the fixture provider's `.calls` stays empty when a workflow is rejected (see [[quota-preflight-rejection]]).

**What worked:** Driving system tests through the SDK's in-process MCP `Client` tests the real interface (TQ-3) without subprocesses. Writing the injection fixture early made SEC-4 testable before FR-5 exists (see [[playlist-write-confirmation]]).

**What failed or surprised:**
- MCP SDK 2.x renamed `FastMCP` to `MCPServer`, and `Tool.inputSchema` to `input_schema`.
- Windows has no tz database, so `tzdata` is now a dependency.
- Schema violations are rejected by the MCP layer with `isError: true`, not our envelope. This is documented in interfaces.md.

**Defects found in self-review, each fixed with a regression test (TQ-8):**

| # | Defect | Risk |
|---|---|---|
| 1 | ID regexes used `match` with `$`, so `…?v=ID%0A` gave an ID with a trailing newline | Malformed IDs reach the API |
| 2 | Writes were retried after a timeout or 5xx | Duplicate playlist (FR-5.9) |
| 3 | A plan with any write was checked against the whole budget | Reads spend the reserve (FR-7.4) |
| 4 | Only pre-flight enforced the budget; retries, extra pages and parallel calls were not capped | Overspend (NFR-1) |
| 5 | Paging had no page cap | Unbounded cost |
| 6 | `yti purge` ran `rmtree` on `YTI_DATA_DIR` and deleted the ledger | Data loss; usage reset |
| 7 | `yti quota` showed 0 unless the shell set `YTI_PROVIDER=live` | Misleading usage |
| 8 | `Period` accepted 2025-13-45; a bare `1:23:45` line became a chapter; non-Latin handles were rejected | Wrong input handling |
| 9 | Negative `Retry-After` crashed `sleep`; non-JSON bodies raised raw errors; a category failure discarded fetched video data | Crashes, lost results |

**Follow-ups:**
- `LiveProvider` has not run against the real API yet. It needs a key and a live test (TQ-5 workflow).
- OAuth (#13) and the 30-day cache (#7).
- Human review of every line before merge.
