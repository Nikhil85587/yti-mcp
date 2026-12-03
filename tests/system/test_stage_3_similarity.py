"""FR-1, FR-2, SEC-3 and NFR-7 through the fixture-backed MCP interface."""

from math import ceil
from time import perf_counter
from typing import Any

import pytest
from mcp import Client

from tests.conftest import MakeContext, provider_calls
from tests.system.test_mcp_server import call
from yti_mcp.app import AppContext
from yti_mcp.server import create_server


@pytest.mark.parametrize(
    ("tool", "parameter", "value"),
    [
        ("find_similar_videos", "video", "https://example.invalid/watch?v=fixtureVid1"),
        ("find_similar_videos", "video", "https://["),
        ("find_similar_videos", "video", "x" * 2049),
        ("find_similar_channels", "channel", "https://example.invalid/@fixturechannelone"),
        ("find_similar_channels", "channel", "https://["),
        ("find_similar_channels", "channel", "@" + "x" * 2048),
    ],
    ids=[
        "video-wrong-host",
        "video-malformed-url",
        "video-oversized",
        "channel-wrong-host",
        "channel-malformed-url",
        "channel-oversized",
    ],
)
async def test_invalid_reference_returns_next_step_without_api_calls(
    ctx: AppContext, tool: str, parameter: str, value: str
) -> None:
    result = await call(ctx, tool, {parameter: value})

    assert result["ok"] is False
    assert result["error"]["code"] == "invalid_input"
    assert result["error"]["next_step"]
    assert provider_calls(ctx) == []


@pytest.mark.parametrize(
    ("tool", "args"),
    [
        ("find_similar_videos", {"video": "fixtureVid1", "limit": 0}),
        ("find_similar_channels", {"channel": "@fixturechannelone", "limit": 51}),
    ],
    ids=["video-limit", "channel-limit"],
)
async def test_out_of_range_limit_costs_no_quota(
    ctx: AppContext, tool: str, args: dict[str, Any]
) -> None:
    result = await call(ctx, tool, args)

    assert result["ok"] is False
    assert result["error"]["code"] == "invalid_input"
    assert result["error"]["next_step"]
    assert provider_calls(ctx) == []


async def test_invalid_shorts_argument_type_costs_no_quota(ctx: AppContext) -> None:
    async with Client(create_server(ctx)) as client:
        result = await client.call_tool(
            "find_similar_videos", {"video": "fixtureVid1", "include_shorts": []}
        )

    assert result.is_error is True
    assert provider_calls(ctx) == []


@pytest.mark.parametrize(
    ("tool", "args", "results_key"),
    [
        ("find_similar_videos", {"video": "fixtureVid1"}, "videos"),
        ("find_similar_channels", {"channel": "@fixturechannelone"}, "channels"),
    ],
    ids=["fr-1", "fr-2"],
)
async def test_similarity_fixture_p95(
    make_context: MakeContext, tool: str, args: dict[str, Any], results_key: str
) -> None:
    durations = []
    for _ in range(20):
        # A new fixture context per sample keeps request quota independent.
        async with Client(create_server(make_context())) as client:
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
