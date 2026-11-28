"""Bounded, read-only account sample for FR-3 and FR-4."""

from dataclasses import dataclass

from yti_mcp.models import PlaylistItem, Subscription, Video
from yti_mcp.providers.base import YouTubeProvider


@dataclass
class Library:
    likes: list[Video]
    subscriptions: list[Subscription]
    additions: list[PlaylistItem]
    videos: dict[str, Video]


def read_library(provider: YouTubeProvider) -> Library:
    likes = provider.list_liked_videos(max_results=200)
    subscriptions = provider.list_subscriptions(max_results=200)
    additions = [
        item
        for playlist in provider.list_my_playlists(max_results=5)
        for item in provider.list_playlist_items(playlist.id, max_results=50, signed_in=True)
    ]
    videos = {v.id: v for v in likes}
    missing = list(dict.fromkeys(i.video_id for i in additions if i.video_id not in videos))
    videos.update((v.id, v) for v in provider.get_videos(missing))
    return Library(likes, subscriptions, additions, videos)
