# Test fixtures

Recorded or synthetic YouTube Data API responses used by the `FixtureProvider` (TQ-5).

- `videos/<videoId>.json`: one `videos.list` item each.
- `channels/<channelId>.json`: one `channels.list` item each.

Rules (NFR-4, SEC-5): no real user data. No real emails, test-account channel names,
liked-video lists or tokens. Anonymise anything recorded from the live API before committing it.
