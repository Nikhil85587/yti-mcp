"""TQ-3 (skeleton): tools are registered and the read-only fetch path works end to end.

Full FR-1..FR-5 system tests through an MCP client session are added with each feature.
"""

from yti_mcp import server

EXPECTED_TOOLS = {
    "get_video_details",
    "find_similar_videos",
    "find_similar_channels",
    "recommend_videos",
    "analyse_engagement",
    "build_playlist_proposal",
    "create_playlist",
    "auth_status",
    "get_quota_status",
}


async def test_all_srs_tools_are_registered() -> None:
    tools = await server.mcp.list_tools()
    assert {t.name for t in tools} == EXPECTED_TOOLS


def test_get_video_details_from_fixture() -> None:
    result = server.get_video_details("https://youtu.be/fixtureVid1")
    assert result["ok"] is True
    assert result["metadata_only"] is True
    assert result["video"]["duration_seconds"] == 14 * 60 + 52


def test_get_video_details_rejects_malformed_id_without_spending_quota() -> None:
    before = server.budget.used
    result = server.get_video_details("https://example.com/not-youtube")
    assert result["ok"] is False
    assert result["error"]["code"] == "invalid_input"
    assert server.budget.used == before


def test_get_video_details_unavailable_video() -> None:
    result = server.get_video_details("doesNotExis")
    assert result["error"]["code"] == "video_unavailable"
