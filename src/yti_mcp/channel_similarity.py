"""FR-2: discover and rank channels using recent public uploads and channel metadata."""

from collections import Counter
from dataclasses import dataclass
from itertools import zip_longest
from statistics import median

from yti_mcp.models import Channel, Video
from yti_mcp.providers.base import YouTubeProvider, unique_in_order
from yti_mcp.similarity import Match, overlap, proximity, search_terms, text_scores, video_text

MAX_CHANNEL_CANDIDATES = 50


@dataclass(frozen=True)
class ChannelProfile:
    channel: Channel
    uploads: list[Video]

    @property
    def text(self) -> str:
        return " ".join(
            [
                self.channel.description,
                *self.channel.keywords,
                *self.channel.topic_categories,
                *(v.title for v in self.uploads),
            ]
        )

    @property
    def primary_category(self) -> str | None:
        categories = Counter(v.category_id for v in self.uploads if v.category_id)
        return categories.most_common(1)[0][0] if categories else None

    @property
    def typical_duration(self) -> float | None:
        lengths = [v.duration_seconds for v in self.uploads if v.duration_seconds]
        return median(lengths) if lengths else None


def public_profile(provider: YouTubeProvider, channel: Channel) -> ChannelProfile | None:
    if channel.video_count == 0 or not channel.uploads_playlist_id:
        return None
    items = provider.list_playlist_items(channel.uploads_playlist_id, max_results=50)
    videos = provider.get_videos([item.video_id for item in items])
    uploads = [v for v in videos if v.privacy_status == "public" and v.channel_id == channel.id]
    return ChannelProfile(channel, uploads) if uploads else None


def discover_channels(provider: YouTubeProvider, seed: ChannelProfile) -> list[str]:
    """Bound each source to one search and interleave unique creators before hydration."""
    channel = seed.channel
    query = search_terms(channel.title, " ".join(channel.keywords), channel.description)
    direct = provider.search_channels(query, max_results=50) if query else []
    titles = [video.title for video in seed.uploads]
    upload_query = search_terms(*titles)
    video_ids = provider.search_videos(upload_query, max_results=50) if upload_query else []
    found = provider.get_videos(video_ids)
    scores = text_scores(" ".join(titles), [video_text(v) for v in found])
    by_similarity = sorted(zip(found, scores, strict=True), key=lambda pair: -pair[1])
    creators = unique_in_order([v.channel_id for v, score in by_similarity if score > 0])
    interleaved = [
        cid for pair in zip_longest(direct, creators) for cid in pair if cid and cid != channel.id
    ]
    return unique_in_order(interleaved)[:MAX_CHANNEL_CANDIDATES]


def rank_channels(seed: ChannelProfile, profiles: list[ChannelProfile]) -> list[Match]:
    text = text_scores(seed.text, [profile.text for profile in profiles])
    category = seed.primary_category
    duration = seed.typical_duration
    matches = []
    for other, cosine in zip(profiles, text, strict=True):
        components = {
            "profile_text": 0.55 * cosine,
            "topics": 0.20 * overlap(seed.channel.topic_categories, other.channel.topic_categories),
            "primary_category": 0.15
            * float(category is not None and category == other.primary_category),
            "upload_duration": 0.10 * proximity(duration, other.typical_duration),
        }
        matches.append(Match(other.channel.id, components))
    return sorted(matches, key=lambda match: (-match.score, match.id))
