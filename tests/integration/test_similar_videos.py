"""FR-1 / TQ-2: candidate filtering and quota through the provider boundary."""

from dataclasses import replace

import pytest

from tests.conftest import MakeContext, provider_calls
from yti_mcp.app import AppContext
from yti_mcp.models import Video
from yti_mcp.tools.planned import find_similar_videos


def test_filters_and_tagless_seed(ctx: AppContext, monkeypatch: pytest.MonkeyPatch) -> None:
    seed = Video("fixtureVid1", "algorithms", "graphs", "c", "C", duration_seconds=400)
    allowed = replace(seed, id="boundary", view_count=100)
    hidden = replace(seed, id="unknown", view_count=None)
    short = replace(allowed, id="short", duration_seconds=180)
    pool = [seed, short, replace(allowed, id="low", view_count=99), allowed, hidden, allowed]
    monkeypatch.setattr(
        ctx.provider, "get_videos", lambda ids: [seed] if ids == [seed.id] else pool
    )
    monkeypatch.setattr(ctx.provider, "search_videos", lambda *args, **kwargs: [v.id for v in pool])
    result = find_similar_videos(ctx, seed.id)
    assert [v["id"] for v in result["data"]["videos"]] == ["boundary", "unknown"]
    assert "no tags" in result["warnings"][0]
    assert short.id in {
        v["id"] for v in find_similar_videos(ctx, seed.id, include_shorts=True)["data"]["videos"]
    }
    seed = replace(seed, duration_seconds=179)
    assert short.id in {v["id"] for v in find_similar_videos(ctx, seed.id)["data"]["videos"]}


def test_over_budget_before_seed_lookup(make_context: MakeContext) -> None:
    ctx = make_context(daily_share=1101)
    assert find_similar_videos(ctx, "fixtureVid1")["error"]["code"] == "quota_budget_exceeded"
    assert provider_calls(ctx) == []
