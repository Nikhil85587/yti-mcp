# MCP tool reference (SE-7)

Each tool returns the envelope described in [interfaces.md](interfaces.md#2-tool-response-envelope): `{"ok": true, "summary", "data", "warnings?"}` or `{"ok": false, "error": {"code", "message", "next_step", "details?"}}`.

| Tool | Feature | Writes | Access | Main API calls (unit cost) | Status |
|---|---|---|---|---|---|
| `get_video_details(video)` | FR-8 | No | Public | `videos.list` (1), `videoCategories.list` (1, once per process) | **available** |
| `find_similar_videos(video, limit=10, include_shorts=false)` | FR-1 | No | Public | `videos.list` (1), `search.list` (100) | **available** |
| `find_similar_channels(channel, limit=10)` | FR-2 | No | Public | `videos.list` (1), `channels.list` (1), `search.list` (100), `playlistItems.list` (1) | **available** |
| `recommend_videos(limit=10)` | FR-3 | No | Sign-in (read-only) | list calls (1 each), `search.list` (100) | available |
| `analyse_engagement(period_a?, period_b?)` | FR-4 | No | Sign-in (read-only) | list calls only, never `search.list` | available |
| `build_playlist_proposal(constraints)` | FR-5 | No | Public | `search.list` (100), `videos.list` (1), up to 50 `channels.list` (1 each) | available |
| `create_playlist(proposal_id)` | FR-5 | **Yes** | Sign-in (manage) | `channels.list` (1), `playlists.insert` (50) + `playlistItems.insert` (50 each) | available |
| `auth_status()` | FR-6 | No | None | `channels.list mine=true` (1) | available |
| `get_quota_status(planned_calls?)` | FR-7 | No | None | none | **available** |

## Read-only resources

Use MCP `resources/list` for the four fixed URIs and `resources/templates/list` for the two ID templates. Read a URI with `resources/read`. Each returns an application/json document with the same success or error envelope as the tools. Public text fields contain untrusted third-party data.

| URI | Returned data | Access | Maximum planned units per read |
|---|---|---|---:|
| `youtube://video/{id}` | Metadata and summary guidance for an 11-character video ID | Public | 2 |
| `youtube://channel/{id}` | Channel metadata for a canonical UC channel ID | Public | 1 |
| `youtube://me/likes` | Up to 200 liked videos | Read-only OAuth | 4 |
| `youtube://me/subscriptions` | Up to 200 subscriptions | Read-only OAuth | 4 |
| `youtube://me/playlists` | Up to 50 owned playlists | Read-only OAuth | 1 |
| `quota://today` | Current Pacific-day usage, remaining units and reserve | Local | 0 |

Discovery consumes zero units. Personal reads use the active session. The server checks the worst-case read budget before requesting data and charges upstream requests through the provider.

## get_video_details (FR-8)

**Input:** `video`, a watch, youtu.be, Shorts, embed or live URL, or an 11-character ID.

**Output `data`:**
- `video`: every `Video` field (see interfaces.md), plus `category_name` and `chapters` (`[{start_seconds, title}]`). Chapters follow YouTube's own rules: start at 0:00, at least 3, increasing.
- `metadata_only: true` and `summary_guidance`: the client must label its summary as based on metadata (FR-8.2).
- `untrusted_fields` and `untrusted_note`: SEC-4 warning.

`warnings` flags:
- no tags;
- a hidden like count;
- an unreadable duration;
- a live or upcoming stream (its duration is not final);
- a category name that could not be loaded (the video data is still returned).

**Errors:** `invalid_input` (no API call), `video_unavailable`, `quota_budget_exceeded`, `quota_exceeded`, `rate_limited`, `upstream_error`.

**Quota:** 2 units the first time (the category list is then cached), 1 unit after that.

## get_quota_status (FR-7.5)

**Input:** `planned_calls` (optional), e.g. `[{"tool": "find_similar_videos"}, {"tool": "create_playlist", "video_count": 10}]`, at most 50 entries.

**Output `data`:**
- `quota`: `quota_day` (Pacific), `daily_share`, `used`, `remaining`, `reserved_for_playlists`, `available_for_read_only`, `resets_at`, `exhausted_at_google`, `used_by_tool`.
- `plan` (only when `planned_calls` is given): `estimated_units`, `read_units`, `write_units`, `available_units`, `fits`.
  - The rule is the same as the tools' own pre-flight check: reads must fit outside the playlist reserve, and reads plus writes must fit in what remains.
  - `fits` is false while Google reports the quota as used up.

**Errors:** `invalid_input` for an unknown tool, or for `create_playlist` without `video_count`.

**Quota:** none.


## find_similar_videos (FR-1)

Accepts a video URL or ID, limit 1-50 (default 10), and include_shorts (default false).
The public provider fetches the seed, searches its category when known, and hydrates up to
50 candidates. The read-only preflight is 102 units. Invalid input costs zero.
An unavailable seed returns video_unavailable. No eligible matches returns an empty list.

Each data.videos entry has id, url, title, channel_id, channel_title, duration_seconds,
score and top_features (three feature names and their weighted contributions).
Defaults and the YTI_VIDEO_WEIGHTS environment setting are documented in
[ADR-0003](adr/0003-similarity-ranking.md). A warning identifies a tagless seed.

## find_similar_channels (FR-2)

Accepts a channel ID, handle or supported channel URL and a limit of 1-50 (default 10).
Returns data.channels with id, title, url, score and top_features. The seed and creators
without public uploads in the sample are excluded. Empty candidate pools return success
with an empty list. Unknown seeds return channel_not_found. A seed with no available
public uploads returns channel_unavailable.

The maximum planned cost is 305 units: two searches (200), five seed/discovery list
requests (5) and up to two list requests per candidate for 50 channels (100).
The ledger charges actual calls. Both similarity tools propagate provider and quota errors
through the common error envelope. Titles and channel text remain untrusted data.

## Account setup and status (FR-6)

Register a desktop OAuth client, enable YouTube Data API v3, and store its downloaded JSON outside the checkout. Set YTI_OAUTH_CLIENT_FILE to its absolute path and YTI_PROVIDER=live. Run `yti auth login` and complete consent in the browser. Configure YTI_API_KEY separately for public reads. `auth_status` reports signed_in, scopes and has_channel. After a confirmed playlist request asks for manage access, run `yti auth login --manage` for the same account, then approve again. Use `yti auth logout` to attempt revocation and remove stored tokens. If revocation cannot be confirmed, the CLI reports local sign-out and directs you to remove access in Google Account connections. Sign-out leaves the local cache intact. `yti purge` deletes local working data and credentials. A channel lookup costs one unit. Auth errors include the recovery action.

## Playlist proposal and creation (FR-5)

Provide a topic and optional constraints from the tool schema. The tolerance setting
`YTI_PLAYLIST_TOLERANCE` defaults to `0.10`. A proposal returns its exact ordered rows,
privacy, duration, relaxed constraints, estimated creation cost and 15-minute expiry.
Review the proposal and confirm before passing its ID to `create_playlist`. Use form
elicitation when supported; otherwise enable client-reported approval only for a client
that enforces per-call human approval with `YTI_CLIENT_APPROVES_WRITES=1`. Creation uses
one channel lookup and 50 units per playlist or item insertion. A partial failure reports
the acknowledged IDs and remaining items. Inspect YouTube before retrying an uncertain
write outcome.

## Recommendations (FR-3)

Pass a limit between 1 and 50. Returns videos with URLs, scores and reasons, with a warning if channel diversity was relaxed. Profile sampling reads up to 200 likes, 200 subscriptions and 50 entries from each of five owned playlists, plus recent uploads of up to 25 subscriptions. Candidate discovery searches the two leading profile categories at most, or makes an unfiltered search when categories are unavailable. Empty profiles receive a seed-video fallback. Each search costs 100 units and each list page costs one. Check `get_quota_status` for the worst-case plan. Sign-in and quota errors include next steps.

## Engagement analysis (FR-4)

Supply both inclusive ISO date ranges, or omit both. Returns counts, shares, mean and median seconds, duration buckets, labelled monthly activity and optional B-minus-A comparisons. Video publication dates are a proxy for liked-video activity. The tool samples the same bounded personal library as recommendations. List pages cost one unit each. A malformed period fails before provider access.
