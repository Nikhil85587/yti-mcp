"""Shared test fixtures. Everything here is offline (TQ-5)."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from yti_mcp.app import AppContext
from yti_mcp.config import Settings
from yti_mcp.errors import YTIError
from yti_mcp.providers import FixtureProvider
from yti_mcp.quota import QuotaLedger, QuotaManager

FIXTURES = Path(__file__).parent / "fixtures"

MakeContext = Callable[..., AppContext]


@pytest.fixture
def fixtures_dir() -> Path:
    return FIXTURES


@pytest.fixture
def make_context() -> MakeContext:
    """Build an AppContext with a fixture provider and an in-memory quota ledger."""

    def _make(
        *,
        daily_share: int = 2000,
        playlist_reserve: int = 1000,
        signed_in: bool = True,
        failures: dict[str, YTIError] | None = None,
        fixture_path: Path = FIXTURES,
    ) -> AppContext:
        settings = Settings(fixtures_dir=fixture_path, daily_share=daily_share)
        quota = QuotaManager(
            QuotaLedger(":memory:"), daily_share=daily_share, playlist_reserve=playlist_reserve
        )
        provider = FixtureProvider(
            fixture_path, on_call=quota.record_call, signed_in=signed_in, failures=failures
        )
        return AppContext(settings=settings, provider=provider, quota=quota)

    return _make


@pytest.fixture
def ctx(make_context: MakeContext) -> AppContext:
    return make_context()


def provider_calls(context: AppContext) -> list[str]:
    provider = context.provider
    assert isinstance(provider, FixtureProvider)
    return provider.calls


CHANNEL_A = "UCfixtureChannelOne00001"
CHANNEL_B = "UCfixtureChannelTwo00002"
CHANNEL_C = "UCfixtureChannelTre00003"


def _write_json(root: Path, name: str, data: Any) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def _video(
    root: Path,
    video_id: str,
    channel_id: str,
    *,
    duration: int = 300,
    views: int = 400,
    category: str = "27",
    privacy: str = "public",
    title: str = "Graph traversal algorithms",
) -> None:
    _write_json(
        root,
        f"videos/{video_id}.json",
        {
            "id": video_id,
            "snippet": {
                "title": title,
                "channelId": channel_id,
                "categoryId": category,
                "publishedAt": "2025-03-14T10:00:00Z",
            },
            "contentDetails": {"duration": f"PT{duration}S"},
            "statistics": {"viewCount": str(views)},
            "status": {"privacyStatus": privacy},
        },
    )


def _saved_videos(root: Path, video_ids: list[str]) -> None:
    playlist = "PLfixtureSaved0001"
    _write_json(root, "me/playlists.json", [{"id": playlist}])
    _write_json(
        root,
        f"playlists/{playlist}.json",
        [
            {
                "snippet": {"position": index, "publishedAt": "2025-06-08T18:20:00Z"},
                "contentDetails": {"videoId": video_id},
            }
            for index, video_id in enumerate(video_ids)
        ],
    )


@pytest.fixture
def recommendation_sample(tmp_path: Path) -> Path:
    liked, saved = "fixtureRec0", "fixtureSav0"
    for video_id, channel in [
        (liked, CHANNEL_A),
        (saved, CHANNEL_A),
        *((f"fixtureA00{i}", CHANNEL_A) for i in range(1, 5)),
        ("fixtureB001", CHANNEL_B),
        ("fixtureC001", CHANNEL_C),
    ]:
        _video(tmp_path, video_id, channel)
    _video(tmp_path, "fixtureB002", CHANNEL_B, category="28", title="Bread baking basics")
    _video(tmp_path, "fixtureC002", CHANNEL_C, title="Graph traversal")
    _video(tmp_path, "fixtureC003", CHANNEL_C, category="28")
    _video(tmp_path, "fixtureLow1", CHANNEL_A, views=99)
    _video(tmp_path, "fixtureSht1", CHANNEL_A, duration=180)
    _video(tmp_path, "fixturePrv1", CHANNEL_A, privacy="private")
    _write_json(tmp_path, "me/liked.json", [liked])
    _saved_videos(tmp_path, [saved])
    _write_json(
        tmp_path,
        "me/subscriptions.json",
        [{"snippet": {"title": "Fixture Channel Two", "resourceId": {"channelId": CHANNEL_B}}}],
    )
    uploads = "UUfixtureChannelTwo00002"
    _write_json(
        tmp_path,
        f"channels/{CHANNEL_B}.json",
        {"id": CHANNEL_B, "contentDetails": {"relatedPlaylists": {"uploads": uploads}}},
    )
    _write_json(
        tmp_path, f"playlists/{uploads}.json", [{"contentDetails": {"videoId": "fixtureB002"}}]
    )
    return tmp_path


@pytest.fixture
def engagement_sample(tmp_path: Path) -> Path:
    ids = [f"fixtureEng{i}" for i in range(1, 6)]
    for video_id, duration, category in zip(
        ids, (239, 240, 1200, 1201, 1200), ("27", "27", "28", "28", "27"), strict=True
    ):
        _video(tmp_path, video_id, CHANNEL_A, duration=duration, category=category)
    _write_json(tmp_path, "me/liked.json", ids[:4])
    _saved_videos(tmp_path, [ids[0], ids[4]])
    _write_json(
        tmp_path,
        "me/subscriptions.json",
        [
            {
                "snippet": {
                    "resourceId": {"channelId": CHANNEL_B},
                    "publishedAt": "2025-06-01T10:00:00Z",
                }
            }
        ],
    )
    _write_json(
        tmp_path,
        "video_categories.json",
        [
            {"id": "27", "snippet": {"title": "Education"}},
            {"id": "28", "snippet": {"title": "Science"}},
        ],
    )
    return tmp_path
