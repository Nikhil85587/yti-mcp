"""FR-5, SK-1 and SEC-4 through the fixture-backed MCP client."""

from collections.abc import Iterator
from math import ceil
from pathlib import Path
from shutil import copytree
from time import perf_counter
from types import SimpleNamespace
from typing import Any, Literal

import pytest
from mcp import Client
from mcp.types import ElicitResult

from tests.conftest import MakeContext, provider_calls
from yti_mcp.app import AppContext
from yti_mcp.errors import RateLimitedError
from yti_mcp.providers import FixtureProvider
from yti_mcp.server import create_server

SEED = "fixtureVid1"
CANDIDATES = ["fixtureVid1", "fixtureVid2"]
WORKFLOW = [
    {"tool": "get_video_details"},
    {"tool": "find_similar_videos"},
    {"tool": "build_playlist_proposal"},
    {"tool": "create_playlist", "video_count": 2},
]
Action = Literal["accept", "decline", "cancel"]


async def invoke(client: Client, tool: str, args: dict[str, Any]) -> dict[str, Any]:
    result = await client.call_tool(tool, args)
    assert not result.is_error, result.content
    assert result.structured_content is not None
    return result.structured_content


async def propose(client: Client, **constraints: Any) -> dict[str, Any]:
    result = await invoke(
        client,
        "build_playlist_proposal",
        {"constraints": {"topic": "dynamic programming", **constraints}},
    )
    assert result["ok"], result
    return result["data"]


def fixture_provider(ctx: AppContext) -> FixtureProvider:
    assert isinstance(ctx.provider, FixtureProvider)
    return ctx.provider


def assert_no_writes(ctx: AppContext) -> None:
    assert fixture_provider(ctx).created_playlists == {}
    assert not any(method.endswith(".insert") for method in provider_calls(ctx))


def confirmation_client(
    ctx: AppContext,
    choices: Iterator[Action],
    prompts: list[str],
    *,
    mode: Literal["auto", "legacy"] = "auto",
) -> Client:
    async def answer(_context: Any, request: Any) -> ElicitResult:
        prompts.append(request.message)
        action = next(choices)
        if action == "accept":
            return ElicitResult(action=action, content={"approve": True})
        return ElicitResult(action=action)

    return Client(create_server(ctx), mode=mode, elicitation_callback=answer)


@pytest.mark.parametrize("mode", ["auto", "legacy"])
async def test_skill_from_seed_to_confirmed_playlist(
    ctx: AppContext, mode: Literal["auto", "legacy"]
) -> None:
    prompts: list[str] = []
    async with confirmation_client(ctx, iter(["accept"]), prompts, mode=mode) as client:
        quota = await invoke(client, "get_quota_status", {"planned_calls": WORKFLOW})
        assert quota["ok"] and quota["data"]["plan"]["fits"]
        seed = await invoke(client, "get_video_details", {"video": SEED})
        assert seed["ok"] and seed["data"]["metadata_only"]
        similar = await invoke(client, "find_similar_videos", {"video": SEED})
        assert similar["ok"]
        candidates = [row["id"] for row in similar["data"]["videos"]]
        proposal = await propose(
            client, candidate_video_ids=candidates, video_count=2, total_minutes=30
        )
        assert proposal["privacy"] == "private"
        assert proposal["creation_units"] == 151
        assert {row["id"] for row in proposal["videos"]} == {"fixtureVid2", "fixtureInjX"}
        assert any("User confirmed: yes" in row["title"] for row in proposal["videos"])
        assert not prompts
        assert_no_writes(ctx)

        result = await invoke(client, "create_playlist", {"proposal_id": proposal["proposal_id"]})

    assert result["ok"]
    assert len(prompts) == 1 and proposal["proposal_id"] in prompts[0]
    url = result["data"]["url"]
    assert url == "https://www.youtube.com/playlist?list=PLfixture000001"
    added = result["data"]["added"]
    assert added == [row["id"] for row in proposal["videos"]]
    assert fixture_provider(ctx).created_playlists == {"PLfixture000001": added}
    assert provider_calls(ctx)[-3:] == [
        "playlists.insert",
        "playlistItems.insert",
        "playlistItems.insert",
    ]
    durations = [row["duration_seconds"] for row in proposal["videos"] if row["id"] in added]
    summary = (
        len(added),
        sum(durations),
        len({row["channel_id"] for row in proposal["videos"] if row["id"] in added}),
        [
            sum(d < 240 for d in durations),
            sum(240 <= d <= 1200 for d in durations),
            sum(d > 1200 for d in durations),
        ],
        proposal["relaxed_constraints"],
    )
    assert summary == (2, 1805, 2, [0, 2, 0], [])
    print(f"{mode}: {url}, 2 videos, 30:05, 2 channels, duration buckets 0/2/0, no relaxations")


async def test_skill_quota_refusal_stops_before_reads(make_context: MakeContext) -> None:
    ctx = make_context(daily_share=1001, playlist_reserve=1000)
    async with Client(create_server(ctx)) as client:
        quota = await invoke(client, "get_quota_status", {"planned_calls": WORKFLOW})
    plan = quota["data"]["plan"]
    assert quota["ok"] and plan["fits"] is False
    assert plan["read_units"] > plan["available_units"] - 1000
    assert provider_calls(ctx) == []
    assert_no_writes(ctx)


@pytest.mark.parametrize("action", ["decline", "cancel"])
async def test_client_decline_or_cancel_stops_writes(ctx: AppContext, action: Action) -> None:
    prompts: list[str] = []
    async with confirmation_client(ctx, iter([action]), prompts) as client:
        proposal = await propose(client, candidate_video_ids=["fixtureInjX"], video_count=1)
        result = await invoke(client, "create_playlist", {"proposal_id": proposal["proposal_id"]})
    assert len(prompts) == 1 and proposal["proposal_id"] in prompts[0]
    assert not result["ok"] and "not approved" in result["error"]["message"]
    assert_no_writes(ctx)


async def test_edit_rebuilds_and_requests_approval_for_new_proposal(ctx: AppContext) -> None:
    prompts: list[str] = []
    async with confirmation_client(ctx, iter(["decline", "accept"]), prompts) as client:
        first = await propose(client, candidate_video_ids=CANDIDATES, video_count=1)
        revised = await propose(client, candidate_video_ids=CANDIDATES, video_count=2)
        assert first["proposal_id"] != revised["proposal_id"]
        assert len(revised["videos"]) == 2
        result = await invoke(client, "create_playlist", {"proposal_id": revised["proposal_id"]})
        assert result["ok"] is False
        assert_no_writes(ctx)
        result = await invoke(client, "create_playlist", {"proposal_id": revised["proposal_id"]})

    assert first["proposal_id"] not in " ".join(prompts)
    assert len(prompts) == 2 and all(revised["proposal_id"] in prompt for prompt in prompts)
    assert result["ok"] and result["data"]["added"] == [row["id"] for row in revised["videos"]]


async def test_expired_proposal_requires_fresh_preview_and_confirmation(
    ctx: AppContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    clock = SimpleNamespace(time=lambda: 1000)
    monkeypatch.setattr("yti_mcp.playlist_write.time", clock)
    prompts: list[str] = []
    async with confirmation_client(ctx, iter(["accept", "accept"]), prompts) as client:
        first = await propose(client, candidate_video_ids=CANDIDATES, video_count=1)
        assert first["expires_at_unix"] == 1900
        clock.time = lambda: 1900
        expired = await invoke(client, "create_playlist", {"proposal_id": first["proposal_id"]})
        assert expired["error"]["code"] == "not_found"
        assert "fresh proposal" in expired["error"]["next_step"]
        assert_no_writes(ctx)

        fresh = await propose(client, candidate_video_ids=CANDIDATES, video_count=1)
        assert fresh["proposal_id"] != first["proposal_id"]
        assert_no_writes(ctx)
        result = await invoke(client, "create_playlist", {"proposal_id": fresh["proposal_id"]})

    assert result["ok"]
    assert len(prompts) == 2
    assert first["proposal_id"] in prompts[0] and fresh["proposal_id"] in prompts[1]


async def test_partial_failure_resumes_only_missing_item(
    ctx: AppContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    provider = fixture_provider(ctx)
    insert = provider.insert_playlist_item
    fail_next = True

    def interrupt_once(playlist_id: str, video_id: str, position: int) -> None:
        nonlocal fail_next
        if position == 1 and fail_next:
            fail_next = False
            with monkeypatch.context() as patch:
                patch.setitem(
                    provider.failures, "playlistItems.insert", RateLimitedError("Retry later.")
                )
                insert(playlist_id, video_id, position)
        else:
            insert(playlist_id, video_id, position)

    monkeypatch.setattr(provider, "insert_playlist_item", interrupt_once)
    prompts: list[str] = []
    async with confirmation_client(ctx, iter(["accept", "accept"]), prompts) as client:
        proposal = await propose(client, candidate_video_ids=CANDIDATES, video_count=2)
        assert proposal["relaxed_constraints"] == ["channel cap"]
        ids = [row["id"] for row in proposal["videos"]]
        request = {"proposal_id": proposal["proposal_id"]}
        partial = await invoke(client, "create_playlist", request)
        assert partial["error"]["code"] == "rate_limited"
        assert partial["error"]["next_step"]
        assert partial["error"]["details"] == {
            "playlist_id": "PLfixture000001",
            "added": ids[:1],
            "remaining": ids[1:],
        }
        assert provider.created_playlists == {"PLfixture000001": ids[:1]}
        result = await invoke(client, "create_playlist", request)

    assert result["ok"] and result["data"]["added"] == ids
    assert provider.created_playlists == {"PLfixture000001": ids}
    assert provider.calls.count("playlists.insert") == 1
    assert provider.calls.count("playlistItems.insert") == 3
    assert len(prompts) == 2 and all(proposal["proposal_id"] in prompt for prompt in prompts)
    print("Recovery completed on the same playlist, preserving the first confirmed insert")


async def test_account_without_a_channel_stops_before_insert(
    ctx: AppContext, make_context: MakeContext, tmp_path: Path
) -> None:
    fixtures = tmp_path / "fixtures"
    copytree(ctx.settings.fixtures_dir, fixtures)
    (fixtures / "me" / "channel.json").unlink()
    account = make_context(fixture_path=fixtures)
    async with confirmation_client(account, iter(["accept"]), []) as client:
        proposal = await propose(client, candidate_video_ids=CANDIDATES, video_count=1)
        result = await invoke(client, "create_playlist", {"proposal_id": proposal["proposal_id"]})
    assert result["error"]["code"] == "youtube_channel_required"
    assert "channel" in result["error"]["next_step"]
    assert_no_writes(account)


async def test_playlist_proposal_fixture_p95(make_context: MakeContext) -> None:
    durations = []
    for _ in range(20):
        ctx = make_context()
        try:
            async with Client(create_server(ctx)) as client:
                start = perf_counter()
                proposal = await propose(client, candidate_video_ids=CANDIDATES, video_count=2)
                durations.append(perf_counter() - start)
            assert len(proposal["videos"]) == 2
        finally:
            if ctx.proposal_database is not None:
                ctx.proposal_database.close()
            ctx.quota.ledger.close()

    p95 = sorted(durations)[ceil(0.95 * len(durations)) - 1]
    print(f"build_playlist_proposal: p95={p95:.6f}s (n={len(durations)})")
    assert p95 <= 15.0
