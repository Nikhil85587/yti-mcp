"""FR-2 / TQ-2: discovery, eligibility and quota in the channel tool."""

from dataclasses import replace

import pytest

from tests.conftest import MakeContext, provider_calls
from yti_mcp.app import AppContext
from yti_mcp.channel_similarity import ChannelProfile, rank_channels
from yti_mcp.models import Channel, Video
from yti_mcp.tools.planned import find_similar_channels


def test_video_discovery_contributes_even_when_channel_search_is_empty(
    ctx: AppContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(ctx.provider, "search_channels", lambda *args, **kwargs: [])
    video = ctx.provider.get_videos(["fixtureVid3"])[0]
    monkeypatch.setattr(ctx.provider, "search_videos", lambda *args, **kwargs: [video.id])
    original = ctx.provider.get_videos

    def videos(ids):
        return [
            replace(v, title="Dynamic Programming With Graphs") if v.id == video.id else v
            for v in original(ids)
        ]

    monkeypatch.setattr(ctx.provider, "get_videos", videos)
    result = find_similar_channels(ctx, "@fixturechannelone")
    assert [c["id"] for c in result["data"]["channels"]] == [video.channel_id]


def test_empty_public_uploads_exclude_candidate(
    ctx: AppContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = ctx.provider.list_playlist_items

    def items(playlist_id: str, *, max_results: int = 50):
        assert max_results == 50
        if playlist_id == "UUfixtureChannelTwo00002":
            return []
        return original(playlist_id, max_results=max_results)

    monkeypatch.setattr(ctx.provider, "list_playlist_items", items)
    assert find_similar_channels(ctx, "@fixturechannelone")["data"]["channels"] == []
    assert (
        find_similar_channels(ctx, "@fixturechanneltwo")["error"]["code"] == "channel_unavailable"
    )
    assert find_similar_channels(ctx, "@unknown")["error"]["code"] == "channel_not_found"


def test_budget_includes_candidate_profiles(make_context: MakeContext) -> None:
    ctx = make_context(daily_share=1304)
    result = find_similar_channels(ctx, "@fixturechannelone")
    assert result["error"]["details"]["needed"] == 305
    assert provider_calls(ctx) == []


def test_profile_similarity_uses_category_duration_and_text() -> None:
    seed = Channel("seed", "Seed", description="algebra", topic_categories=("math",))
    video = Video("v", "vectors", "", "seed", "Seed", duration_seconds=1200, category_id="27")
    first = ChannelProfile(seed, [video])
    same = ChannelProfile(replace(seed, id="same"), [video])
    other = ChannelProfile(
        Channel("other", "Other", description="travel"),
        [replace(video, title="mountains", duration_seconds=600, category_id="19")],
    )
    top, bottom = rank_channels(first, [other, same])
    assert top.id == "same" and top.score == pytest.approx(1)
    assert bottom.features["upload_duration"] == pytest.approx(0.05)
    assert bottom.features["topics"] == bottom.features["primary_category"] == 0


def test_equal_channel_scores_use_id_order_and_explain_top_contributions() -> None:
    seed = Channel("seed", "Seed", description="algebra", topic_categories=("math",))
    video = Video("v", "vectors", "", "seed", "Seed", duration_seconds=1200, category_id="27")
    profile = ChannelProfile(seed, [video])
    candidates = [ChannelProfile(replace(seed, id=key), [video]) for key in ("b", "a")]

    first, second = rank_channels(profile, candidates)

    assert (first.id, second.id) == ("a", "b")
    assert first.score == second.score == pytest.approx(1)
    assert [row["feature"] for row in first.explanation()] == [
        "profile_text",
        "topics",
        "primary_category",
    ]
