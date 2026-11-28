"""Provider backed by recorded JSON fixtures (TQ-5). Never touches the network.

It behaves like the live provider in the ways tests care about: it reports every
simulated request through ``on_call`` (so quota is charged and requests can be counted),
batches IDs in 50s, pages list results, and can be told to fail a given API method with
any ``YTIError`` to drive negative tests (TQ-4).

Fixture layout (see tests/fixtures/README.md)::

    videos/<videoId>.json          one videos.list item
    channels/<channelId>.json      one channels.list item
    handles.json                   {"@handle": "UC..."}
    playlists/<playlistId>.json    list of playlistItems.list items
    video_categories.json          list of videoCategories.list items
    me/channel.json                the signed-in user's channel (omit = no channel)
    me/liked.json                  list of liked video IDs
    me/subscriptions.json          list of subscriptions.list items
    me/playlists.json              list of playlists.list items
"""

from __future__ import annotations

import itertools
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from yti_mcp.errors import AuthRequiredError, YTIError
from yti_mcp.models import Channel, PlaylistItem, PlaylistSummary, Privacy, Subscription, Video
from yti_mcp.providers.base import (
    MAX_IDS_PER_REQUEST,
    CallHook,
    VideoDuration,
    available_video,
    batches,
)


class FixtureProvider:
    def __init__(
        self,
        fixtures_dir: Path,
        *,
        on_call: CallHook | None = None,
        signed_in: bool = True,
        failures: dict[str, YTIError] | None = None,
    ) -> None:
        self.fixtures_dir = fixtures_dir
        self.signed_in = signed_in
        self.failures: dict[str, YTIError] = dict(failures or {})
        self.calls: list[str] = []  # every simulated API request, in order
        self.created_playlists: dict[str, list[str]] = {}
        self._on_call = on_call
        self._ids = itertools.count(1)

    # --- Helpers -----------------------------------------------------------------

    def _call(self, method: str) -> None:
        if self._on_call is not None:
            self._on_call(method)
        self.calls.append(method)
        if method in self.failures:
            raise self.failures[method]

    def _require_user(self) -> None:
        if not self.signed_in:
            raise AuthRequiredError("This needs you to sign in to YouTube.")

    def _read(self, *parts: str) -> Any:
        """Load one fixture file. The file must sit directly in its expected folder, so an
        ID such as ``../handles`` can never read a different fixture or escape the folder."""
        folder = self.fixtures_dir.joinpath(*parts[:-1]).resolve()
        path = folder.joinpath(parts[-1]).resolve()
        if path.parent != folder or not path.is_file():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def _all(self, folder: str) -> list[dict[str, Any]]:
        directory = self.fixtures_dir / folder
        return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(directory.glob("*.json"))]

    def _pages(self, method: str, total: int, max_results: int) -> None:
        pages = max(1, -(-min(total, max_results) // MAX_IDS_PER_REQUEST))
        for _ in range(pages):
            self._call(method)

    # --- Public data -------------------------------------------------------------

    def get_videos(self, video_ids: Sequence[str]) -> list[Video]:
        out: list[Video] = []
        for batch in batches(video_ids):
            self._call("videos.list")
            for vid in batch:
                item = self._read("videos", f"{vid}.json")
                if item is not None and available_video(item):
                    out.append(Video.from_api(item))
        return out

    def get_channels(self, channel_ids: Sequence[str]) -> list[Channel]:
        out: list[Channel] = []
        for batch in batches(channel_ids):
            self._call("channels.list")
            for cid in batch:
                item = self._read("channels", f"{cid}.json")
                if item is not None:
                    out.append(Channel.from_api(item))
        return out

    def resolve_handle(self, handle: str) -> Channel | None:
        self._call("channels.list")
        handles: dict[str, str] = self._read("handles.json") or {}
        cid = {k.lower(): v for k, v in handles.items()}.get(handle.lower())
        item = self._read("channels", f"{cid}.json") if cid else None
        return Channel.from_api(item) if item else None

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
        self._call("search.list")
        words = {w for w in query.lower().split() if len(w) > 2}
        hits: list[str] = []
        for item in self._all("videos"):
            video = Video.from_api(item)
            if category_id and video.category_id != category_id:
                continue
            if channel_id and video.channel_id != channel_id:
                continue
            if not _duration_matches(video.duration_seconds, video_duration):
                continue
            text = " ".join([video.title, video.description, *video.tags]).lower()
            if not words or any(w in text for w in words):
                hits.append(video.id)
        return hits[: min(max_results, MAX_IDS_PER_REQUEST)]

    def search_channels(self, query: str, *, max_results: int = 25) -> list[str]:
        self._call("search.list")
        words = {w for w in query.lower().split() if len(w) > 2}
        hits: list[str] = []
        for item in self._all("channels"):
            channel = Channel.from_api(item)
            text = " ".join([channel.title, channel.description, *channel.keywords]).lower()
            if not words or any(w in text for w in words):
                hits.append(channel.id)
        return hits[: min(max_results, MAX_IDS_PER_REQUEST)]

    def list_playlist_items(
        self, playlist_id: str, *, max_results: int = 50, signed_in: bool = False
    ) -> list[PlaylistItem]:
        if signed_in:
            self._require_user()
        items = self._read("playlists", f"{playlist_id}.json")
        if items is None and playlist_id in self.created_playlists:
            items = [
                {"snippet": {"position": i}, "contentDetails": {"videoId": v}}
                for i, v in enumerate(self.created_playlists[playlist_id])
            ]
        items = items or []
        self._pages("playlistItems.list", len(items), max_results)
        return [PlaylistItem.from_api(i) for i in items[:max_results]]

    def list_video_categories(self, region: str) -> dict[str, str]:
        self._call("videoCategories.list")
        items = self._read("video_categories.json") or []
        return {i["id"]: i.get("snippet", {}).get("title", "") for i in items}

    # --- Signed-in user ----------------------------------------------------------

    def get_my_channel(self) -> Channel | None:
        self._require_user()
        self._call("channels.list")
        item = self._read("me", "channel.json")
        return Channel.from_api(item) if item else None

    def list_liked_videos(self, *, max_results: int = 200) -> list[Video]:
        self._require_user()
        ids: list[str] = (self._read("me", "liked.json") or [])[:max_results]
        self._pages("videos.list", len(ids), max_results)
        found = []
        for vid in ids:
            item = self._read("videos", f"{vid}.json")
            if item is not None:
                found.append(Video.from_api(item))
        return found

    def list_subscriptions(self, *, max_results: int = 200) -> list[Subscription]:
        self._require_user()
        items = (self._read("me", "subscriptions.json") or [])[:max_results]
        self._pages("subscriptions.list", len(items), max_results)
        return [Subscription.from_api(i) for i in items]

    def list_my_playlists(self, *, max_results: int = 50) -> list[PlaylistSummary]:
        self._require_user()
        items = (self._read("me", "playlists.json") or [])[:max_results]
        self._pages("playlists.list", len(items), max_results)
        return [PlaylistSummary.from_api(i) for i in items]

    def insert_playlist(self, title: str, description: str, privacy: Privacy) -> str:
        self._require_user()
        self._call("playlists.insert")
        playlist_id = f"PLfixture{next(self._ids):06d}"
        self.created_playlists[playlist_id] = []
        return playlist_id

    def insert_playlist_item(self, playlist_id: str, video_id: str, position: int) -> None:
        self._require_user()
        self._call("playlistItems.insert")
        self.created_playlists.setdefault(playlist_id, []).insert(position, video_id)


def _duration_matches(seconds: int | None, wanted: VideoDuration | None) -> bool:
    """search.list videoDuration: short < 4 min, medium 4-20 min, long > 20 min."""
    if wanted in (None, "any"):
        return True
    if seconds is None:
        return False
    if wanted == "short":
        return seconds < 240
    if wanted == "medium":
        return 240 <= seconds <= 1200
    return seconds > 1200
