"""Provider interface isolating the YouTube Data API (SE-6).

Services depend only on this protocol. ``LiveProvider`` talks to the API;
``FixtureProvider`` serves recorded responses for CI (TQ-5).
"""

from __future__ import annotations

from typing import Any, Protocol

Resource = dict[str, Any]


class YouTubeProvider(Protocol):
    def get_videos(self, video_ids: list[str]) -> list[Resource]:
        """videos.list (part=snippet,contentDetails,statistics,topicDetails), up to 50 IDs."""
        ...

    def get_channels(self, channel_ids: list[str]) -> list[Resource]:
        """channels.list, up to 50 IDs."""
        ...

    def search_videos(self, query: str, *, max_results: int = 50, **filters: Any) -> list[str]:
        """search.list (type=video); returns video IDs."""
        ...
