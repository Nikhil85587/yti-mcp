"""FR-3, FR-4, TQ-3, TQ-4 and NFR-7 through fixture-backed MCP calls."""

from math import ceil
from pathlib import Path
from time import perf_counter
from typing import Any

import pytest
from mcp import Client

from tests.conftest import MakeContext, provider_calls
from tests.system.test_mcp_server import call
from yti_mcp.server import create_server

READ_TOOLS = ("recommend_videos", "analyse_engagement")


@pytest.mark.parametrize("tool", READ_TOOLS)
async def test_personal_tools_require_sign_in_before_provider_calls(
    make_context: MakeContext, tool: str
) -> None:
    ctx = make_context(signed_in=False)
    result = await call(ctx, tool)

    assert result["ok"] is False
    assert result["error"]["code"] == "auth_required"
    assert result["error"]["next_step"]
    assert provider_calls(ctx) == []


async def test_cold_start_returns_an_alternative_without_search(
    make_context: MakeContext, tmp_path: Path
) -> None:
    ctx = make_context(fixture_path=tmp_path)
    result = await call(ctx, "recommend_videos", {"limit": 6})

    assert result["ok"]
    assert result["data"] == {"videos": [], "cold_start": True}
    assert "find_similar_videos" in result["summary"]
    assert "search.list" not in provider_calls(ctx)


async def test_engagement_comparison_handles_an_empty_period(
    make_context: MakeContext, engagement_sample: Path
) -> None:
    ctx = make_context(fixture_path=engagement_sample)
    result = await call(
        ctx,
        "analyse_engagement",
        {
            "period_a": {"start": "2025-03-01", "end": "2025-03-31"},
            "period_b": {"start": "2025-07-01", "end": "2025-07-31"},
        },
    )

    assert result["ok"]
    comparison = result["data"]["comparison"]
    assert comparison["period_a"]["count"] == 4
    assert comparison["period_b"]["summary"] == "No activity in this period"
    assert comparison["change"]["count"] == -4
    assert "search.list" not in provider_calls(ctx)


@pytest.mark.parametrize(
    ("tool", "args", "fixture_name", "results_key"),
    [
        ("recommend_videos", {"limit": 6}, "recommendation_sample", "videos"),
        ("analyse_engagement", {}, "engagement_sample", "monthly_trends"),
    ],
    ids=["fr-3", "fr-4"],
)
async def test_account_fixture_p95(
    make_context: MakeContext,
    request: pytest.FixtureRequest,
    tool: str,
    args: dict[str, Any],
    fixture_name: str,
    results_key: str,
) -> None:
    sample = request.getfixturevalue(fixture_name)
    durations = []
    for _ in range(20):
        ctx = make_context(fixture_path=sample)
        async with Client(create_server(ctx)) as client:
            start = perf_counter()
            result = await client.call_tool(tool, args)
            durations.append(perf_counter() - start)
        assert result.is_error is False
        assert result.structured_content is not None
        assert result.structured_content["ok"] is True
        assert result.structured_content["data"][results_key]

    p95 = sorted(durations)[ceil(0.95 * len(durations)) - 1]
    print(f"{tool}: p95={p95:.6f}s (n={len(durations)})")
    assert p95 <= 5.0
