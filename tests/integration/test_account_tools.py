"""FR-3 and FR-4 with fixture data and the real provider and quota boundaries."""

import json
from collections import Counter
from datetime import date
from pathlib import Path

from tests.conftest import CHANNEL_A, CHANNEL_B, MakeContext, provider_calls
from yti_mcp.models import Period
from yti_mcp.quota import estimate_cost, plan_for_tool
from yti_mcp.tools.planned import analyse_engagement, recommend_videos


def test_recommendations_exclude_known_and_ineligible_videos_and_balance_creators(
    make_context: MakeContext, recommendation_sample: Path
) -> None:
    ctx = make_context(fixture_path=recommendation_sample)
    result = recommend_videos(ctx, limit=6)

    assert result["ok"]
    rows = result["data"]["videos"]
    ids = {row["id"] for row in rows}
    assert len(rows) == len(ids) == 6
    assert "fixtureB002" in ids  # sourced from the subscribed channel’s uploads
    assert not ids & {"fixtureRec0", "fixtureSav0", "fixtureLow1", "fixtureSht1", "fixturePrv1"}
    assert set(Counter(row["channel_id"] for row in rows).values()) == {2}
    assert all(row["reason"] for row in rows)
    assert result["data"]["relaxation_applied"] is False
    assert provider_calls(ctx).count("search.list") == 1
    assert provider_calls(ctx).count("playlistItems.list") == 2


def test_short_candidate_pool_relaxes_the_creator_cap_and_explains_it(
    make_context: MakeContext, recommendation_sample: Path
) -> None:
    (recommendation_sample / "videos/fixtureC002.json").unlink()
    result = recommend_videos(make_context(fixture_path=recommendation_sample), limit=6)

    assert result["ok"]
    rows = result["data"]["videos"]
    assert len(rows) == 6
    assert sum(row["channel_id"] == CHANNEL_A for row in rows) == 3
    assert result["data"]["relaxation_applied"] is True
    assert "Channel cap relaxed to fill the list." in result["warnings"]


def test_recommendations_use_engagement_to_break_equal_profile_scores(
    make_context: MakeContext, recommendation_sample: Path
) -> None:
    for video_id, likes in [("fixtureA001", "1"), ("fixtureA002", "80")]:
        path = recommendation_sample / f"videos/{video_id}.json"
        item = json.loads(path.read_text(encoding="utf-8"))
        item["statistics"].update(likeCount=likes, commentCount="0")
        path.write_text(json.dumps(item), encoding="utf-8")

    result = recommend_videos(make_context(fixture_path=recommendation_sample), limit=6)

    assert result["ok"]
    rows = [row for row in result["data"]["videos"] if row["channel_id"] == CHANNEL_A]
    assert [row["id"] for row in rows] == ["fixtureA002", "fixtureA001"]
    assert rows[0]["score"] == rows[1]["score"]


def test_recommendations_search_both_leading_categories_with_quota_preflight(
    make_context: MakeContext, recommendation_sample: Path
) -> None:
    saved = recommendation_sample / "videos/fixtureSav0.json"
    item = json.loads(saved.read_text(encoding="utf-8"))
    item["snippet"]["categoryId"] = "28"
    saved.write_text(json.dumps(item), encoding="utf-8")

    ctx = make_context(fixture_path=recommendation_sample)
    result = recommend_videos(ctx, limit=10)

    assert result["ok"]
    assert "fixtureC003" in {row["id"] for row in result["data"]["videos"]}
    assert provider_calls(ctx).count("search.list") == 2
    planned = plan_for_tool("recommend_videos")
    assert not Counter(provider_calls(ctx)) - Counter(planned)

    constrained = make_context(
        fixture_path=recommendation_sample, daily_share=1000 + estimate_cost(planned) - 1
    )
    blocked = recommend_videos(constrained, limit=10)
    assert blocked["error"]["code"] == "quota_budget_exceeded"
    assert provider_calls(constrained) == []


def test_engagement_uses_activity_dates_and_reports_period_deltas(
    make_context: MakeContext, engagement_sample: Path
) -> None:
    ctx = make_context(fixture_path=engagement_sample)
    march = Period(start=date(2025, 3, 1), end=date(2025, 3, 31))
    june = Period(start=date(2025, 6, 1), end=date(2025, 6, 30))
    result = analyse_engagement(ctx, march, june)

    assert result["ok"]
    report = result["data"]
    assert report["monthly_trends"] == {
        "subscription_date": {"2025-06": 1},
        "video_publish_date": {"2025-03": 4},
        "playlist_item_added_date": {"2025-06": 2},
    }
    comparison = report["comparison"]
    assert comparison["period_a"]["count"] == 4
    assert comparison["period_b"]["count"] == 3
    assert comparison["period_b"]["categories"]["Education"] == {"count": 2, "percent": 100.0}
    assert comparison["period_b"]["channels"][CHANNEL_B]["count"] == 1
    assert comparison["change"] == {
        "count": -1,
        "categories_percentage_points": {"Education": 50.0, "Science": -50.0},
        "duration_buckets_percentage_points": {"under_4": 25.0, "4_to_20": 0.0, "over_20": -25.0},
    }
    assert provider_calls(ctx) and all(method.endswith(".list") for method in provider_calls(ctx))
    assert "search.list" not in provider_calls(ctx)
