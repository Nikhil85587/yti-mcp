# MCP tool reference (SE-7)

Each tool returns structured JSON and a short human-readable summary. Errors return `{"ok": false, "error": {"code", "message", "next_step"}}`.

| Tool | Feature | Writes | Access | Main API calls (unit cost) |
|---|---|---|---|---|
| `get_video_details(video)` | FR-8 | No | Public | `videos.list` (1) |
| `find_similar_videos(video, limit=10)` | FR-1 | No | Public | `videos.list` (1), `search.list` (100) |
| `find_similar_channels(channel, limit=10)` | FR-2 | No | Public | `channels.list` (1), `search.list` (100), `playlistItems.list` (1) |
| `recommend_videos(limit=10)` | FR-3 | No | Sign-in (read-only) | list calls (1 each), `search.list` (100) |
| `analyse_engagement(period_a?, period_b?)` | FR-4 | No | Sign-in (read-only) | list calls only, never `search.list` |
| `build_playlist_proposal(constraints)` | FR-5 | No | Public | `search.list` (100), `videos.list` (1) |
| `create_playlist(proposal_id)` | FR-5 | **Yes** | Sign-in (manage) | `playlists.insert` (50) + `playlistItems.insert` (50 each) |
| `auth_status()` | FR-6 | No | None | `channels.list mine=true` (1) |
| `get_quota_status(planned_calls?)` | FR-7 | No | None | none |

Resources: `youtube://video/{id}`, `youtube://channel/{id}`, `youtube://me/likes`, `youtube://me/subscriptions`, `youtube://me/playlists`, `quota://today`.

Error codes so far: `invalid_input`, `video_unavailable`, `channel_not_found`, `quota_budget_exceeded`, `not_implemented`.

*Each tool's section is filled in (inputs, outputs, errors, quota) as it is implemented.*
