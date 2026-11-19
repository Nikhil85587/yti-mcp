"""Provider for the real YouTube Data API v3 (CON-1: official API only).

Not implemented yet (tracked in the FR issues). It must use a 10 s timeout per request
(SRS Section 3.4), request only the parts/fields it needs, and batch up to 50 IDs per call.
"""

from __future__ import annotations

from typing import Any

from yti_mcp.errors import NotImplementedYetError
from yti_mcp.providers.base import Resource


class LiveProvider:
    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key

    def get_videos(self, video_ids: list[str]) -> list[Resource]:
        raise NotImplementedYetError("LiveProvider.get_videos is not implemented yet.")

    def get_channels(self, channel_ids: list[str]) -> list[Resource]:
        raise NotImplementedYetError("LiveProvider.get_channels is not implemented yet.")

    def search_videos(self, query: str, *, max_results: int = 50, **filters: Any) -> list[str]:
        raise NotImplementedYetError("LiveProvider.search_videos is not implemented yet.")
