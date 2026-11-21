---
type: research
created: 2026-11-21
tags: [research, engagement, timestamps, duration-buckets, quota]
source: "docs/srs/SRS.docx, section 4.4"
author: yashaswini450
requirements: [FR-4, CON-2, TQ-1, TQ-6]
---

# How do engagement trends assign timestamps, bucket durations and compare periods using only list calls?

- Attribute each monthly trend series strictly to the API timestamp for that activity and label the series with its timestamp source (`FR-4.2`): subscription trends use `subscriptions.snippet.publishedAt`, playlist-addition trends use `playlistItems.snippet.publishedAt`, and video-publication trends (e.g., for liked videos where the API does not expose a `likedAt` date) use `videos.snippet.publishedAt` (or `contentDetails.videoPublishedAt`).
- Resolve category IDs to human-readable names via `videoCategories.list` and report top channels and categories by both item count and percentage share (`FR-4.1`).
- Classify video runtimes into three fixed duration buckets—under 4 minutes ($< 240\text{ s}$), 4 to 20 minutes ($240\text{ s} \le d \le 1200\text{ s}$), and over 20 minutes ($> 1200\text{ s}$)—alongside the sample mean and median duration (`FR-4.3`).
- Compare two user-specified periods `[start_a, end_a]` and `[start_b, end_b]` by computing deltas in total activity count, category percentage shares and duration bucket shares; if either period has zero items, return a clear `"no activity in this period"` summary rather than an error (`FR-4.4`).
- Execute the entire analysis using only 1-unit `list` endpoints (`videos.list`, `subscriptions.list`, `playlists.list`, `playlistItems.list`, `videoCategories.list`), never 100-unit `search.list` calls (`FR-4.5`, `CON-2`).

## Worked example and test expectations

- **Worked example (March publish vs. June playlist addition, `FR-4.2` & `FR-4.4`):** Suppose video `vid_graph_01` (duration `PT15M30S`, category `27` Education) was published on `2026-03-14T10:00:00Z` (`contentDetails.videoPublishedAt`) and added to the user's "Algorithms" playlist on `2026-06-08T18:20:00Z` (`playlistItems.snippet.publishedAt`).
  - In the **playlist-addition trend** (`timestamp_source: "playlist_item_added_at"`), `vid_graph_01` counts toward **`2026-06` (June)**.
  - In a **video-publication trend** (`timestamp_source: "video_published_at"`), the same video counts toward **`2026-03` (March)**.
  - When comparing playlist additions between Q1 (`2026-01` to `2026-03`, 0 additions) and Q2 (`2026-04` to `2026-06`, 1 addition of `PT15M30S`), Q1 reports `"no activity in this period"`, Q2 places 100% of playlist additions in the `4 to 20 min` bucket with mean and median `930s`, and the period delta reports `+1` total count.
- **Unit and quota test expectations (`TQ-1`, `TQ-6`):**
  1. Verify that a fixture item published in March and added to a playlist in June increments `2026-06` in the playlist-addition trend and carries the explicit timestamp label (`FR-4.2`).
  2. Verify boundary durations (`239s` → under 4 min, `240s` and `1200s` → 4 to 20 min, `1201s` → over 20 min) plus exact mean and median calculation (`FR-4.3`).
  3. Verify on the mock/fixture provider that `analyse_engagement` invokes zero `search.list` calls and handles an empty comparison window without raising an exception (`FR-4.4`, `FR-4.5`).

## Why it matters for YTI-MCP

YouTube's Data API v3 does not expose when a video was watched or liked, only when a channel was subscribed to, when an item was added to a playlist, and when a video was originally published. Keeping those timestamps distinct—and restricting `FR-4` to 1-unit `list` calls—prevents misleading analytics and protects the daily 10,000-unit quota budget.

Source: [Project SRS](../../docs/srs/SRS.docx), section 4.4. Tracking: [issue #11](https://github.com/Nikhil85587/yti-mcp/issues/11).

Related: [[engagement-trend-timestamps]] · [[youtube-api-quota]] · [[project-statement]] · [[stage-1-requirements]]
