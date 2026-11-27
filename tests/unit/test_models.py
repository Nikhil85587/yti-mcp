"""TQ-1: converting API resources into shared models; tool input models (FR-5.1)."""

import pytest
from pydantic import ValidationError

from yti_mcp.models import (
    Channel,
    Period,
    PlannedCall,
    PlaylistConstraints,
    PlaylistItem,
    Subscription,
    Video,
)


def test_video_from_api_full() -> None:
    item = {
        "id": "abcdefghijk",
        "snippet": {
            "title": "T",
            "description": "D",
            "channelId": "UC" + "x" * 22,
            "channelTitle": "C",
            "categoryId": "27",
            "tags": ["a", "b"],
            "defaultAudioLanguage": "en-US",
        },
        "contentDetails": {"duration": "PT4M"},
        "statistics": {"viewCount": "10", "likeCount": "2", "commentCount": "1"},
        "status": {"privacyStatus": "public"},
    }
    v = Video.from_api(item)
    assert v.duration_seconds == 240
    assert (v.view_count, v.like_count, v.comment_count) == (10, 2, 1)
    assert v.tags == ("a", "b")
    assert v.to_dict()["url"] == "https://www.youtube.com/watch?v=abcdefghijk"


def test_hidden_counts_are_none_not_zero() -> None:
    v = Video.from_api({"id": "abcdefghijk", "statistics": {"viewCount": "5"}})
    assert v.like_count is None
    assert v.comment_count is None
    assert v.tags == ()
    assert v.duration_seconds is None


def test_channel_keywords_and_hidden_subscribers() -> None:
    c = Channel.from_api(
        {
            "id": "UC" + "y" * 22,
            "snippet": {"title": "Ch", "customUrl": "somechannel"},
            "statistics": {"subscriberCount": "999", "hiddenSubscriberCount": True},
            "brandingSettings": {"channel": {"keywords": 'maths "dynamic programming" dp'}},
            "contentDetails": {"relatedPlaylists": {"uploads": "UU" + "y" * 22}},
        }
    )
    assert c.keywords == ("maths", "dynamic programming", "dp")
    assert c.subscriber_count is None
    assert c.handle == "@somechannel"
    assert c.uploads_playlist_id == "UU" + "y" * 22


def test_channel_keywords_with_unbalanced_quotes() -> None:
    c = Channel.from_api(
        {"id": "UC" + "z" * 22, "brandingSettings": {"channel": {"keywords": 'a "b c'}}}
    )
    assert c.keywords == ("a", "b", "c")


def test_playlist_item_and_subscription_timestamps() -> None:
    item = PlaylistItem.from_api(
        {
            "snippet": {"publishedAt": "2025-06-01T00:00:00Z", "position": 3},
            "contentDetails": {
                "videoId": "abcdefghijk",
                "videoPublishedAt": "2025-03-01T00:00:00Z",
            },
        }
    )
    assert item.added_at == "2025-06-01T00:00:00Z"
    assert item.video_published_at == "2025-03-01T00:00:00Z"
    sub = Subscription.from_api(
        {
            "snippet": {
                "title": "X",
                "publishedAt": "2025-01-01T00:00:00Z",
                "resourceId": {"channelId": "UC" + "q" * 22},
            }
        }
    )
    assert sub.subscribed_at == "2025-01-01T00:00:00Z"


def test_period_accepts_real_dates() -> None:
    p = Period(start="2025-01-01", end="2025-02-28")  # type: ignore[arg-type]
    assert p.start < p.end


@pytest.mark.parametrize(
    ("start", "end"),
    [("2025-13-45", "2025-12-01"), ("2025-02-30", "2025-03-01"), ("yesterday", "2025-01-01")],
)
def test_period_rejects_impossible_dates(start: str, end: str) -> None:
    """Regression: a regex pattern accepted 2025-13-45."""
    with pytest.raises(ValidationError):
        Period(start=start, end=end)  # type: ignore[arg-type]


def test_playlist_constraints_defaults() -> None:
    c = PlaylistConstraints(topic="  dynamic programming ")
    assert c.topic == "dynamic programming"
    assert c.privacy == "private"
    assert c.include_shorts is False


@pytest.mark.parametrize(
    "kwargs",
    [
        {"topic": "   "},
        {"topic": "x", "max_video_minutes": 0},
        {"topic": "x", "video_count": 20},  # FR-5.2: more than 19 videos
        {"topic": "x", "language": "english!"},
        {"topic": "x", "privacy": "secret"},
        {"topic": "x", "unknown_field": 1},
        {"topic": "x", "candidate_video_ids": ["v" * 201]},  # SEC-3: oversized item
        {"topic": "x", "exclude_channels": [""]},
    ],
)
def test_playlist_constraints_reject_invalid(kwargs: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        PlaylistConstraints(**kwargs)  # type: ignore[arg-type]


def test_planned_call_tool_name_is_bounded() -> None:
    with pytest.raises(ValidationError):
        PlannedCall(tool="x" * 65)
