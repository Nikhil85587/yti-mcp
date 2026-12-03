"""SEC-3 and TQ-4: invalid MCP arguments are rejected before provider access."""

from typing import Any

import pytest
from mcp import Client
from mcp.types import ElicitResult

from tests.conftest import provider_calls
from yti_mcp.app import AppContext
from yti_mcp.server import create_server

BAD_REFERENCES: tuple[object, ...] = ("", ["fixtureVid1"], "x" * 2049, "invalid<>reference")
BAD_LIMITS: tuple[object, ...] = (-1, 51, "invalid", [10])


def invalid_calls() -> list[Any]:
    cases = []
    for tool, field in (
        ("get_video_details", "video"),
        ("find_similar_videos", "video"),
        ("find_similar_channels", "channel"),
    ):
        cases.extend(
            pytest.param(tool, {field: value}, id=f"{tool}-{field}-{i}")
            for i, value in enumerate(BAD_REFERENCES)
        )
    for tool, args in (
        ("find_similar_videos", {"video": "fixtureVid1"}),
        ("find_similar_channels", {"channel": "UCfixtureChannelOne00001"}),
        ("recommend_videos", {}),
    ):
        cases.extend(
            pytest.param(tool, {**args, "limit": value}, id=f"{tool}-limit-{i}")
            for i, value in enumerate(BAD_LIMITS)
        )
    cases.append(
        pytest.param(
            "find_similar_videos",
            {"video": "fixtureVid1", "include_shorts": []},
            id="similar-videos-shorts",
        )
    )
    period = {"start": "2025-01-01", "end": "2025-01-02"}
    for field in ("period_a", "period_b"):
        for date_field in ("start", "end"):
            cases.append(
                pytest.param(
                    "analyse_engagement",
                    {
                        "period_a": period,
                        "period_b": period,
                        field: {**period, date_field: "x" * 80},
                    },
                    id=f"engagement-{field}-{date_field}",
                )
            )
    constraint_cases = (
        ("topic", "x" * 201),
        ("total_minutes", 1441),
        ("max_video_minutes", 721),
        ("language", "invalid<>language"),
        ("video_count", 20),
        ("privacy", "unknown"),
        ("include_shorts", {}),
        ("exclude_channels", ["@valid"] * 51),
        ("exclude_videos", ["fixtureVid1"] * 201),
        ("candidate_video_ids", ["fixtureVid1"] * 51),
        ("exclude_channels", ["invalid<>reference"]),
        ("exclude_videos", ["invalid<>reference"]),
        ("candidate_video_ids", ["invalid<>reference"]),
    )
    for index, (field, value) in enumerate(constraint_cases):
        cases.append(
            pytest.param(
                "build_playlist_proposal",
                {"constraints": {"topic": "algorithms", field: value}},
                id=f"proposal-{field}-{index}",
            )
        )
    for index, value in enumerate(
        (
            {"tool": "x" * 65},
            {"tool": "invalid<>tool"},
            {"tool": "create_playlist", "video_count": 51},
        )
    ):
        cases.append(
            pytest.param("get_quota_status", {"planned_calls": [value]}, id=f"quota-item-{index}")
        )
    cases.append(
        pytest.param(
            "get_quota_status",
            {"planned_calls": [{"tool": "auth_status"}] * 51},
            id="quota-too-many-calls",
        )
    )
    return cases


@pytest.mark.parametrize(("tool", "arguments"), invalid_calls())
async def test_invalid_arguments_cost_no_quota(
    ctx: AppContext, tool: str, arguments: dict[str, Any]
) -> None:
    async with Client(create_server(ctx)) as client:
        result = await client.call_tool(tool, arguments)

    if not result.is_error:
        assert result.structured_content is not None
        assert result.structured_content["ok"] is False
        assert result.structured_content["error"]["code"] == "invalid_input"
        assert result.structured_content["error"]["next_step"]
    assert provider_calls(ctx) == []
    assert ctx.quota.used_today() == 0


@pytest.mark.parametrize("proposal_id", [[], "x" * 2049], ids=["wrong-type", "oversized"])
async def test_invalid_proposal_id_is_rejected_before_prompt(
    ctx: AppContext, proposal_id: object
) -> None:
    prompts = []

    async def decline(_context: Any, request: Any) -> ElicitResult:
        prompts.append(request.message)
        return ElicitResult(action="decline")

    async with Client(create_server(ctx), elicitation_callback=decline) as client:
        result = await client.call_tool("create_playlist", {"proposal_id": proposal_id})
    assert result.is_error
    assert not prompts
    assert provider_calls(ctx) == []
    assert ctx.quota.used_today() == 0
