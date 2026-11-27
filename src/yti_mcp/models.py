"""Shared data formats (frozen interface, docs/interfaces.md).

Providers convert raw YouTube API resources into these types, so services (FR-1 to FR-5)
never parse API JSON themselves (SE-6). Counts the API hides or omits are ``None``,
never 0, so "hidden" can be treated as neutral (FR-1.10).

Text fields (titles, descriptions, tags, keywords) come from third parties and are
untrusted: services and tools must never treat them as instructions (SEC-4).
"""

from __future__ import annotations

import shlex
from dataclasses import asdict, dataclass, field
from datetime import date
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from yti_mcp.parsing.duration import parse_iso8601_duration

ApiItem = dict[str, Any]


def _int_or_none(value: Any) -> int | None:
    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None


@dataclass(frozen=True)
class Video:
    id: str
    title: str
    description: str
    channel_id: str
    channel_title: str
    published_at: str | None = None
    category_id: str | None = None
    tags: tuple[str, ...] = ()
    duration_seconds: int | None = None  # None = unknown/unparseable (§6.2.2)
    view_count: int | None = None
    like_count: int | None = None  # None = hidden or disabled
    comment_count: int | None = None  # None = comments disabled
    default_audio_language: str | None = None
    default_language: str | None = None
    topic_categories: tuple[str, ...] = ()
    privacy_status: str | None = None
    live_broadcast_content: str | None = None  # "none" | "live" | "upcoming"

    @classmethod
    def from_api(cls, item: ApiItem) -> Video:
        snippet = item.get("snippet", {})
        details = item.get("contentDetails", {})
        stats = item.get("statistics", {})
        topics = item.get("topicDetails", {})
        status = item.get("status", {})
        return cls(
            id=item["id"],
            title=snippet.get("title", ""),
            description=snippet.get("description", ""),
            channel_id=snippet.get("channelId", ""),
            channel_title=snippet.get("channelTitle", ""),
            published_at=snippet.get("publishedAt"),
            category_id=snippet.get("categoryId"),
            tags=tuple(snippet.get("tags", ())),
            duration_seconds=parse_iso8601_duration(details.get("duration")),
            view_count=_int_or_none(stats.get("viewCount")),
            like_count=_int_or_none(stats.get("likeCount")),
            comment_count=_int_or_none(stats.get("commentCount")),
            default_audio_language=snippet.get("defaultAudioLanguage"),
            default_language=snippet.get("defaultLanguage"),
            topic_categories=tuple(topics.get("topicCategories", ())),
            privacy_status=status.get("privacyStatus"),
            live_broadcast_content=snippet.get("liveBroadcastContent"),
        )

    @property
    def url(self) -> str:
        return f"https://www.youtube.com/watch?v={self.id}"

    def to_dict(self) -> dict[str, Any]:
        out = asdict(self)
        out["tags"] = list(self.tags)
        out["topic_categories"] = list(self.topic_categories)
        out["url"] = self.url
        return out


@dataclass(frozen=True)
class Channel:
    id: str
    title: str
    description: str = ""
    handle: str | None = None  # e.g. "@somechannel" (snippet.customUrl)
    keywords: tuple[str, ...] = ()
    topic_categories: tuple[str, ...] = ()
    uploads_playlist_id: str | None = None
    video_count: int | None = None
    subscriber_count: int | None = None  # None = hidden
    published_at: str | None = None

    @classmethod
    def from_api(cls, item: ApiItem) -> Channel:
        snippet = item.get("snippet", {})
        stats = item.get("statistics", {})
        related = item.get("contentDetails", {}).get("relatedPlaylists", {})
        branding = item.get("brandingSettings", {}).get("channel", {})
        topics = item.get("topicDetails", {})
        handle = snippet.get("customUrl")
        if handle and not handle.startswith("@"):
            handle = f"@{handle}"
        return cls(
            id=item["id"],
            title=snippet.get("title", ""),
            description=snippet.get("description", ""),
            handle=handle,
            keywords=_split_keywords(branding.get("keywords", "")),
            topic_categories=tuple(topics.get("topicCategories", ())),
            uploads_playlist_id=related.get("uploads"),
            video_count=_int_or_none(stats.get("videoCount")),
            subscriber_count=None
            if stats.get("hiddenSubscriberCount")
            else _int_or_none(stats.get("subscriberCount")),
            published_at=snippet.get("publishedAt"),
        )

    @property
    def url(self) -> str:
        return f"https://www.youtube.com/channel/{self.id}"

    def to_dict(self) -> dict[str, Any]:
        out = asdict(self)
        out["keywords"] = list(self.keywords)
        out["topic_categories"] = list(self.topic_categories)
        out["url"] = self.url
        return out


def _split_keywords(raw: str) -> tuple[str, ...]:
    """Channel keywords are space-separated, with multi-word keywords in double quotes."""
    if not raw:
        return ()
    try:
        return tuple(shlex.split(raw))
    except ValueError:  # unbalanced quotes in third-party data
        return tuple(raw.replace('"', " ").split())


@dataclass(frozen=True)
class PlaylistItem:
    """One entry of a playlist (playlistItems.list). ``added_at`` drives FR-4.2 trends."""

    video_id: str
    added_at: str | None = None
    position: int | None = None
    video_published_at: str | None = None

    @classmethod
    def from_api(cls, item: ApiItem) -> PlaylistItem:
        snippet = item.get("snippet", {})
        details = item.get("contentDetails", {})
        return cls(
            video_id=details.get("videoId") or snippet.get("resourceId", {}).get("videoId", ""),
            added_at=snippet.get("publishedAt"),
            position=_int_or_none(snippet.get("position")),
            video_published_at=details.get("videoPublishedAt"),
        )


@dataclass(frozen=True)
class Subscription:
    """A channel the signed-in user subscribes to. ``subscribed_at`` drives FR-4.2."""

    channel_id: str
    channel_title: str
    subscribed_at: str | None = None

    @classmethod
    def from_api(cls, item: ApiItem) -> Subscription:
        snippet = item.get("snippet", {})
        return cls(
            channel_id=snippet.get("resourceId", {}).get("channelId", ""),
            channel_title=snippet.get("title", ""),
            subscribed_at=snippet.get("publishedAt"),
        )


@dataclass(frozen=True)
class PlaylistSummary:
    """One of the signed-in user's own playlists (playlists.list mine=true)."""

    id: str
    title: str
    item_count: int | None = None
    published_at: str | None = None
    privacy_status: str | None = None

    @classmethod
    def from_api(cls, item: ApiItem) -> PlaylistSummary:
        snippet = item.get("snippet", {})
        return cls(
            id=item["id"],
            title=snippet.get("title", ""),
            item_count=_int_or_none(item.get("contentDetails", {}).get("itemCount")),
            published_at=snippet.get("publishedAt"),
            privacy_status=item.get("status", {}).get("privacyStatus"),
        )


# --- Tool input models (part of the MCP tool schemas) -------------------------------


Privacy = Literal["private", "unlisted", "public"]

# A URL, handle or ID supplied inside a list. Bounded so oversized input is rejected
# by the schema (SEC-3); the tool then validates its exact format.
RefStr = Annotated[str, Field(min_length=1, max_length=200)]


class PlaylistConstraints(BaseModel):
    """FR-5.1 constraint object for ``build_playlist_proposal``.

    Field ranges are only syntactic checks. FR-5.2 feasibility checks (for example,
    a total shorter than the shortest allowed video) belong to the playlist service.
    """

    model_config = ConfigDict(extra="forbid")

    topic: str = Field(min_length=1, max_length=200, description="What the playlist is about.")
    total_minutes: int | None = Field(
        default=None, ge=1, le=24 * 60, description="Target total duration in minutes."
    )
    max_video_minutes: int | None = Field(
        default=None, ge=1, le=12 * 60, description="No video may be longer than this."
    )
    language: str | None = Field(
        default=None,
        pattern=r"^[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*$",
        description="BCP 47 language code, e.g. 'en' or 'hi' (SRS §6.4).",
    )
    video_count: int | None = Field(
        default=None, ge=1, le=19, description="Number of videos (at most 19, FR-5.2)."
    )
    privacy: Privacy = Field(default="private", description="Privacy of the created playlist.")
    include_shorts: bool = Field(default=False, description="Allow Shorts (FR-1.8).")
    exclude_channels: list[RefStr] = Field(
        default_factory=list, max_length=50, description="Channel URLs, @handles or IDs to skip."
    )
    exclude_videos: list[RefStr] = Field(
        default_factory=list, max_length=200, description="Video URLs or IDs to skip."
    )
    candidate_video_ids: list[RefStr] = Field(
        default_factory=list,
        max_length=50,
        description="Pick only from these videos (e.g. FR-1 results) instead of searching.",
    )

    @field_validator("topic")
    @classmethod
    def _strip_topic(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("topic must not be blank")
        return value


class Period(BaseModel):
    """A closed date range for FR-4.4 comparisons (ISO dates, inclusive).

    ``date`` (not a string pattern) so impossible dates such as 2025-13-45 are rejected.
    """

    model_config = ConfigDict(extra="forbid")

    start: date = Field(description="First day, YYYY-MM-DD.")
    end: date = Field(description="Last day (inclusive), YYYY-MM-DD.")


class PlannedCall(BaseModel):
    """One planned tool call, for quota estimates (FR-7.5, SK-1.1)."""

    model_config = ConfigDict(extra="forbid")

    tool: str = Field(max_length=64, description="Tool name, e.g. 'find_similar_videos'.")
    video_count: int | None = Field(
        default=None, ge=0, le=50, description="For create_playlist: number of videos to insert."
    )


@dataclass
class ToolResult:
    """Success envelope. ``summary`` is the short human-readable line (SRS §3.1)."""

    data: dict[str, Any]
    summary: str
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"ok": True, "summary": self.summary, "data": self.data}
        if self.warnings:
            out["warnings"] = self.warnings
        return out
