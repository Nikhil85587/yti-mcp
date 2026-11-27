"""TQ-6: a workflow that would exceed the budget is rejected before any API call.

The fixture provider counts every simulated request, which is how these tests prove
"zero API requests" (team plan, B1 research question 2).
"""

from __future__ import annotations

from tests.conftest import MakeContext, provider_calls
from yti_mcp.tools.video import get_video_details


def test_over_budget_tool_makes_zero_requests(make_context: MakeContext) -> None:
    ctx = make_context(daily_share=1001, playlist_reserve=1000)  # 1 unit for reads
    result = get_video_details(ctx, "fixtureVid1")  # needs 2 units
    assert result["ok"] is False
    assert result["error"]["code"] == "quota_budget_exceeded"
    assert result["error"]["details"]["needed"] == 2
    assert provider_calls(ctx) == []
    assert ctx.quota.used_today() == 0


def test_successful_tool_charges_the_ledger(make_context: MakeContext) -> None:
    ctx = make_context()
    assert get_video_details(ctx, "fixtureVid1")["ok"] is True
    assert provider_calls(ctx) == ["videos.list", "videoCategories.list"]
    assert ctx.quota.status()["used_by_tool"] == {"get_video_details": 2}

    # Categories are cached, so the second call needs only videos.list.
    get_video_details(ctx, "fixtureVid2")
    assert ctx.quota.status()["used_by_tool"] == {"get_video_details": 3}


def test_ledger_failure_means_no_request(make_context: MakeContext) -> None:
    ctx = make_context()
    ctx.quota.ledger.close()
    result = get_video_details(ctx, "fixtureVid1")
    assert result["ok"] is False
    assert "quota ledger" in result["error"]["message"]
    assert provider_calls(ctx) == []
