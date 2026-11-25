# Test fixtures

Synthetic YouTube Data API responses served by `FixtureProvider` (TQ-5). Layout:

| Path | Contents |
|---|---|
| `videos/<videoId>.json` | one `videos.list` item |
| `channels/<channelId>.json` | one `channels.list` item |
| `handles.json` | `{"@handle": "UC…"}` for `resolve_handle` |
| `playlists/<playlistId>.json` | list of `playlistItems.list` items (`UU…` = a channel's uploads) |
| `video_categories.json` | `videoCategories.list` items |
| `me/channel.json` | the signed-in test user's channel (delete it to simulate "no channel") |
| `me/liked.json`, `me/subscriptions.json`, `me/playlists.json` | the signed-in test user's data |

Videos with a purpose:

| ID | Why it exists |
|---|---|
| `fixtureVid1` | Normal video with tags and three chapters |
| `fixtureVid2` | Same channel and topic as Vid1 (similarity tests) |
| `fixtureVid3` | No tags and a hidden like count (TQ-4, FR-1.7, FR-1.10), different category |
| `fixtureShrt` | A Short (45 s, `#shorts`), for FR-1.8 |
| `fixturePriv` | Private, so it must never be returned |
| `fixtureInjX` | Prompt-injection title, tags and description (SEC-4) |
| `fixtureLive` | A live stream that has not ended (duration `P0D`) |

Rules (NFR-4, SEC-5): **no real user data.** No real emails, real channel names of test accounts, liked-video lists or tokens. Anonymise anything recorded from the live API before committing it. IDs must still match the real ID formats (11-character video IDs, `UC` + 22-character channel IDs).
