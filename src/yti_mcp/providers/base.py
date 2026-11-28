"""Provider interface isolating the YouTube Data API v3 (SE-6, ADR-0002).

Services (FR-1 to FR-5) depend only on this protocol and the types in ``yti_mcp.models``.
``LiveProvider`` calls the real API; ``FixtureProvider`` serves recorded JSON for tests
and CI (TQ-5). Both report every API request through ``on_call`` *before* making it,
so the quota ledger sees every unit (FR-7.2).

Conventions every implementation follows:

- Missing, private or deleted resources are simply absent from list results; callers
  decide whether that is an error (for example ``video_unavailable`` for a seed video).
- Results keep the order of the requested IDs, without duplicates.
- ID lists are sent in batches of at most 50 per request (SRS §3.3).
- Failures are raised as ``yti_mcp.errors.YTIError`` subclasses, never raw HTTP errors.
- Methods marked *signed-in* raise ``AuthRequiredError`` when there is no user session.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Literal, Protocol

from yti_mcp.models import (
    ApiItem,
    Channel,
    PlaylistItem,
    PlaylistSummary,
    Privacy,
    Subscription,
    Video,
)

CallHook = Callable[[str], None]
"""Called with the API method name (e.g. ``"search.list"``) before each request."""

VideoDuration = Literal["any", "short", "medium", "long"]

MAX_IDS_PER_REQUEST = 50


class YouTubeProvider(Protocol):
    # --- Public data (API key) -------------------------------------------------

    def get_videos(self, video_ids: Sequence[str]) -> list[Video]:
        """videos.list (snippet, contentDetails, statistics, topicDetails, status)."""
        ...

    def get_channels(self, channel_ids: Sequence[str]) -> list[Channel]:
        """channels.list (snippet, contentDetails, statistics, topicDetails, brandingSettings)."""
        ...

    def resolve_handle(self, handle: str) -> Channel | None:
        """channels.list forHandle=@handle (FR-2.1)."""
        ...

    def search_videos(
        self,
        query: str,
        *,
        max_results: int = 50,
        category_id: str | None = None,
        relevance_language: str | None = None,
        video_duration: VideoDuration | None = None,
        channel_id: str | None = None,
    ) -> list[str]:
        """search.list type=video (100 units). Returns video IDs only; fetch details
        with ``get_videos``."""
        ...

    def search_channels(self, query: str, *, max_results: int = 25) -> list[str]:
        """search.list type=channel (100 units). Returns channel IDs."""
        ...

    def list_playlist_items(
        self, playlist_id: str, *, max_results: int = 50, signed_in: bool = False
    ) -> list[PlaylistItem]:
        """playlistItems.list, paging as needed (1 unit per page of 50). Use a channel's
        ``uploads_playlist_id`` to get its recent uploads (FR-2.2, FR-3.3)."""
        ...

    def list_video_categories(self, region: str) -> dict[str, str]:
        """videoCategories.list → {category_id: name} (FR-4.1, SRS §6.4)."""
        ...

    # --- Signed-in user (OAuth, FR-6) ------------------------------------------

    def get_my_channel(self) -> Channel | None:
        """*signed-in* channels.list mine=true. None when the account has no channel."""
        ...

    def list_liked_videos(self, *, max_results: int = 200) -> list[Video]:
        """*signed-in* videos.list myRating=like (FR-3, FR-4)."""
        ...

    def list_subscriptions(self, *, max_results: int = 200) -> list[Subscription]:
        """*signed-in* subscriptions.list mine=true, API default (relevance) order."""
        ...

    def list_my_playlists(self, *, max_results: int = 50) -> list[PlaylistSummary]:
        """*signed-in* playlists.list mine=true."""
        ...

    def insert_playlist(self, title: str, description: str, privacy: Privacy) -> str:
        """*signed-in, manage scope* playlists.insert (50 units). Returns the playlist ID."""
        ...

    def insert_playlist_item(self, playlist_id: str, video_id: str, position: int) -> None:
        """*signed-in, manage scope* playlistItems.insert (50 units)."""
        ...


def available_video(item: ApiItem) -> bool:
    """Some list responses still include metadata for unavailable videos (FR-1.5)."""
    status = item.get("status", {})
    return status.get("privacyStatus") != "private" and status.get("uploadStatus") not in {
        "deleted",
        "failed",
        "rejected",
    }


def unique_in_order(ids: Sequence[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for i in ids:
        if i not in seen:
            seen.add(i)
            out.append(i)
    return out


def batches(ids: Sequence[str], size: int = MAX_IDS_PER_REQUEST) -> list[list[str]]:
    unique = unique_in_order(ids)
    return [unique[i : i + size] for i in range(0, len(unique), size)]
