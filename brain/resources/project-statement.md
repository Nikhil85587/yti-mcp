---
type: resource
created: 2026-11-19
tags: [requirements, project-statement]
source: docs/references/project-statement.pdf
requirements: [FR-1, FR-2, FR-3, FR-4, FR-5, SK-1, TQ-1, TQ-2, TQ-3, TQ-4, TQ-5, TQ-6]
---

# Project statement (distilled)

**Problem:** YouTube's engagement algorithm pushes noise when a learner wants focused, structurally similar material.
**Solution:** an MCP server that lets an AI client curate from objective metadata via the official YouTube Data API v3.

## Functional requirements
- **FR-1 Similar videos**: from a URL or ID, return a ranked list.
- **FR-2 Similar channels**: from a URL, handle or ID, return a ranked list.
- **FR-3 Recommendations**: based on the user's likes, subscriptions and playlists.
- **FR-4 Engagement analysis**: top channels and categories, trends, duration preferences, period comparison.
- **FR-5 Playlist creation**: natural-language constraints. Show the proposal and create it **only after explicit confirmation**.
- There is no related-videos endpoint and no watch history, so we compute similarity ourselves (TF-IDF, cosine similarity, weighted scoring).

## Product skill
`video-to-playlist`: summarise → similar videos (FR-1) → propose and confirm → create (FR-5) → short analysis.

## Testing
TQ-1 unit · TQ-2 integration · TQ-3 end-to-end through MCP · TQ-4 negative cases (bad IDs, private videos, missing tags, quotaExceeded, youtubeSignupRequired, expired tokens, rate limits) · TQ-5 fixtures in CI, live tests scheduled · TQ-6 reject over-budget workflows before any call. Security: minimum scopes, no secrets, input validation, prompt injection, no personal data.

## Constraints
Official API only · 10,000 units/day (see [[youtube-api-quota]]) · refresh tokens in Testing mode expire after 7 days · an account without a channel cannot create playlists.

Related: [[sdlc-requirements]]
