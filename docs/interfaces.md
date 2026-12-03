# Shared interfaces

**Status** — Implemented tool contract awaiting sign-off from Team A and Team B under [issue #28](https://github.com/Nikhil85587/yti-mcp/issues/28). The shared models and errors landed in [PR #29](https://github.com/Nikhil85587/yti-mcp/pull/29). The MCP tool wiring landed in [PR #32](https://github.com/Nikhil85587/yti-mcp/pull/32). Changes to the contract require a PR that updates this document, the implementation and its tests together, with one approval from each team.

Source: SRS §3.3, §4 and §6.2. Decisions: [ADR-0002](adr/0002-python-mcp-sdk-stdio-provider-interface.md).

Owners follow the team plan (`Context/YouTube_MCP_Team_Plan_with_Second_Brain.pdf`):

| Role | Member | GitHub | Owns |
|---|---|---|---|
| A1 | Hanish | `HanishPenumarti` | FR-1, FR-2 |
| A2 | Yashaswini | `yashaswini450` | FR-3, FR-4 |
| B1 | Nikhil | `Nikhil85587` | MCP server and tool registration, OAuth, YouTube provider, quota, common errors |
| B2 | Keyur | `Kulkarnikeyur` | FR-5, video-to-playlist skill |

## 1. Layers

```
AI client ──MCP/stdio──▶ server.py ──▶ tools/*.py ──▶ services (FR-1..FR-5) ──▶ YouTubeProvider ──▶ YouTube API
                          (wiring)     (envelope,       (Team A / Team B)        (Live | Fixture)
                                        validation,
                                        quota preflight)
```

| Module | Owner | Purpose |
|---|---|---|
| `yti_mcp/server.py` | B1 (Nikhil) | Registers tools, their descriptions and annotations. No logic. |
| `yti_mcp/tools/` | tool owner | One function per tool: validate → preflight → call service → `ToolResult`. |
| `yti_mcp/models.py` | shared (written by B1, Nikhil) | Data types below. Changes need both teams. |
| `yti_mcp/errors.py` | shared (written by B1, Nikhil) | Error codes below. |
| `yti_mcp/providers/` | B1 (Nikhil) | The only code that talks to YouTube (SE-6). |
| `yti_mcp/quota.py` | B1 (Nikhil) | Cost table, tool plans, ledger, pre-flight (FR-7). |
| Feature modules such as `yti_mcp/similarity.py` and `yti_mcp/channel_similarity.py` | feature owner | Work with shared models and the provider interface. HTTP transport belongs to the live provider. |

## 2. Tool response envelope

Every tool returns JSON with `ok`:

```json
{ "ok": true,  "summary": "one human-readable line", "data": { ... }, "warnings": ["optional"] }
{ "ok": false, "error": { "code": "video_unavailable", "message": "...", "next_step": "...", "details": { } } }
```

- `summary` is shown to the user (SRS §3.1). `next_step` is always present (NFR-5).
- Arguments that break a tool's JSON schema (wrong type, out-of-range field in a pydantic model) are rejected by the MCP layer with `isError: true` before the tool runs. They cost no quota.
- Unexpected exceptions become `internal_error`, with no internals leaked.

### Error codes (`yti_mcp/errors.py`)

| Code | When | Retry? |
|---|---|---|
| `invalid_input` | A parameter failed validation. No API call was made. | Fix input |
| `video_unavailable` | Video private, deleted or not returned | No |
| `channel_not_found` / `channel_unavailable` | FR-2 lookups | No |
| `not_found` | Other missing resource (playlist, proposal) | No |
| `quota_budget_exceeded` | Our pre-flight check refused the workflow (FR-7.3), or a call beyond the plan (a retry or extra page) would pass the share or spend the reserve on reads. `details`: `needed`, `available` (pre-flight only), `resets_at` | After reset |
| `quota_exceeded` | Google returned `quotaExceeded`. Never retried. `details.resets_at`. Later calls are refused locally until the reset, without contacting Google. | After reset |
| `rate_limited` | Still rate-limited after 3 retries with backoff | Later |
| `auth_required` | Needs sign-in or an extra scope | After `yti auth login` |
| `reauth_required` | Refresh token expired or revoked (CON-4) | After `yti auth login` |
| `youtube_channel_required` | `youtubeSignupRequired` (CON-5) | After creating a channel |
| `upstream_error` | YouTube timeout, 5xx, unreadable response, bad API key. For a **write**, the change may or may not have been applied, so check before retrying (FR-5.9). | Later |
| `not_implemented` | Tool is registered but its feature has not landed. `details.issue` names the issue. | n/a |
| `internal_error` | Bug | Report |

## 3. Tools

| Tool | Parameters | Owner, issue |
|---|---|---|
| `get_video_details` | `video: str` | B1 Nikhil, #15 (done) |
| `find_similar_videos` | `video: str, limit: int = 10 (1–50), include_shorts: bool = false` | A1 Hanish, #8 |
| `find_similar_channels` | `channel: str, limit: int = 10 (1–50)` | A1 Hanish, #9 |
| `recommend_videos` | `limit: int = 10 (1–50)` | A2 Yashaswini, #10 |
| `analyse_engagement` | `period_a?: Period, period_b?: Period` (both or neither) | A2 Yashaswini, #11 |
| `build_playlist_proposal` | `constraints: PlaylistConstraints` | B2 Keyur, #12 |
| `create_playlist` | `proposal_id: str` | B2 Keyur, #12 |
| `auth_status` | none | B1 Nikhil, #13 |
| `get_quota_status` | `planned_calls?: list[PlannedCall]` | B1 Nikhil, #14 (done) |

The [server wiring](../src/yti_mcp/server.py) defines the public tool schemas. The [MCP system tests](../tests/system/test_mcp_server.py) exercise the registered tools and error envelope. The server obtains playlist approval from the MCP client before it calls the internal creation handler. The public `create_playlist` schema takes a proposal ID.

The MCP resource registrations listed in SRS §3.3 are planned. The current server exposes tool calls for video and channel metadata and for account-based recommendations and engagement analysis. See the [design baseline](design.md#logical-data-model-and-storage).

Accepted input formats (`yti_mcp/parsing/ids.py`):
- **Videos:** a bare 11-character ID, or a `youtube.com/watch?v=`, `youtu.be/`, `/shorts/`, `/embed/`, `/live/` or `youtube-nocookie.com/embed/` URL.
- **Channels:** a `UC` + 22-character ID, an `@handle` (3–30 characters, any script), or a `youtube.com/channel/…` or `youtube.com/@…` URL. Legacy `/c/` and `/user/` URLs are not supported.

## 4. Data types (`yti_mcp/models.py`)

Immutable dataclasses. Hidden or missing numbers are `None`, never 0 (treat as neutral, FR-1.10).

- **`Video`**: `id, title, description, channel_id, channel_title, published_at, category_id, tags, duration_seconds (None = unparseable), view_count, like_count, comment_count, default_audio_language, default_language, topic_categories, privacy_status, live_broadcast_content`, plus `.url` and `.to_dict()`.
- **`Channel`**: `id, title, description, handle, keywords, topic_categories, uploads_playlist_id, video_count, subscriber_count, published_at`.
- **`PlaylistItem`**: `video_id, added_at` (the date it was saved, for FR-4.2), `position, video_published_at`.
- **`Subscription`**: `channel_id, channel_title, subscribed_at`.
- **`PlaylistSummary`**: `id, title, item_count, published_at, privacy_status`.
- **`PlaylistConstraints`** (FR-5.1, pydantic): `topic` (required), `total_minutes`, `max_video_minutes`, `language` (BCP 47), `video_count` (≤ 19), `privacy` (`private` by default), `include_shorts` (false), `exclude_channels`, `exclude_videos`, `candidate_video_ids`.
- **`Period`**: `start`, `end` (dates as YYYY-MM-DD, inclusive). Impossible dates are rejected.
- **`PlannedCall`**: `tool`, `video_count` (for `create_playlist`).

**All text fields are untrusted third-party data (SEC-4).** Never interpolate them into instructions, and never treat them as confirmation.

## 5. Provider (`yti_mcp/providers/base.py`)

| Method | API call (units) | Notes |
|---|---|---|
| `get_videos(ids)` | videos.list (1 per 50 IDs) | Missing or private IDs are omitted; request order is kept |
| `get_channels(ids)` | channels.list (1 per 50) | |
| `resolve_handle("@x")` | channels.list (1) | `None` if unknown |
| `search_videos(query, max_results, category_id, relevance_language, video_duration, channel_id)` | search.list (**100**) | Returns IDs only |
| `search_channels(query, max_results)` | search.list (**100**) | Returns IDs only |
| `list_playlist_items(playlist_id, max_results)` | playlistItems.list (1 per page of 50) | `[]` if the playlist does not exist |
| `list_video_categories(region)` | videoCategories.list (1) | `{id: name}` |
| `get_my_channel()` | channels.list (1), signed-in | `None` = no channel |
| `list_liked_videos / list_subscriptions / list_my_playlists` | 1 per page, signed-in | |
| `insert_playlist / insert_playlist_item` | **50** each, manage scope | |

Retries (`LiveProvider`): rate limits and failed connections are retried up to 3 times with backoff. Timeouts, dropped connections and 5xx are retried for **reads only**: a write may already have been applied, so it is never repeated automatically. List methods fetch at most `ceil(max_results / 50)` pages.

In tests, use `FixtureProvider` (`tests/fixtures/`). It counts requests in `.calls` and can fail any method: `FixtureProvider(dir, failures={"search.list": QuotaExceededError("x")})`.

## 6. Quota rules for tool authors (FR-7)

1. Validate input **before** anything else.
2. Call `ctx.quota.preflight(planned_methods, tool=NAME)` with the worst-case API calls **before** the first provider call. Reads must fit outside the playlist reserve, and reads plus writes must fit in what remains.
3. Keep your tool's entry in `quota.TOOL_PLANS` accurate. `get_quota_status` and SK-1.1 use it.
4. Never call `search.list` from FR-4 (FR-4.5).

Even if a plan is too low, the ledger enforces the budget on every request: one atomic check-and-record per call. A read that would touch the playlist reserve, or any call that would pass the daily share, is refused before it is sent. This also holds when tool calls run in parallel threads or several `yti serve` processes share the ledger.

The `tool_handler` decorator attributes every provider call to the tool in the ledger, and turns errors into the envelope.
