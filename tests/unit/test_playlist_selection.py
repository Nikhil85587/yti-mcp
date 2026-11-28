"""TQ-1: playlist selection applies FR-5 hard constraints before ranking."""

import pytest

from tests.conftest import MakeContext, provider_calls
from yti_mcp.errors import InvalidInputError
from yti_mcp.models import PlaylistConstraints
from yti_mcp.playlist_selection import choose


def test_selects_supplied_video_matching_language_and_duration(
    make_context: MakeContext,
) -> None:
    ctx = make_context()
    result = choose(
        ctx,
        PlaylistConstraints(
            topic="dynamic programming",
            total_minutes=15,
            max_video_minutes=15,
            language="EN",
            candidate_video_ids=["fixtureVid1"],
        ),
    )

    assert [video.id for video, _ in result] == ["fixtureVid1"]
    assert provider_calls(ctx) == ["videos.list"]


@pytest.mark.parametrize(
    "constraints",
    [
        PlaylistConstraints(
            topic="dynamic programming",
            max_video_minutes=10,
            candidate_video_ids=["fixtureVid1"],
        ),
        PlaylistConstraints(
            topic="dynamic programming",
            total_minutes=25,
            candidate_video_ids=["fixtureVid1"],
        ),
        PlaylistConstraints(
            topic="dynamic programming",
            candidate_video_ids=["fixtureVid1"],
            exclude_videos=["fixtureVid1"],
        ),
    ],
)
def test_rejects_candidates_violating_hard_constraints(
    make_context: MakeContext, constraints: PlaylistConstraints
) -> None:
    ctx = make_context()

    with pytest.raises(InvalidInputError):
        choose(ctx, constraints)
