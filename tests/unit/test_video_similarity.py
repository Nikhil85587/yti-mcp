"""FR-1 / TQ-1: relevance, hidden evidence and the engagement boundary."""

from dataclasses import replace

import pytest

from yti_mcp.config import Settings
from yti_mcp.errors import InvalidInputError
from yti_mcp.models import Video
from yti_mcp.similarity import is_short, rank_videos, text_scores


def test_text_similarity_uses_corpus_and_handles_missing_text() -> None:
    identical, common, rare, empty = text_scores(
        "graphs algorithms", ["graphs algorithms", "graphs", "algorithms", ""]
    )
    assert identical == pytest.approx(1)
    assert common == pytest.approx(rare)
    assert empty == 0
    repeated, distinctive, _ = text_scores("graphs algorithms", ["graphs", "algorithms", "graphs"])
    assert distinctive > repeated


@pytest.mark.parametrize(("seconds", "expected"), [(180, True), (181, False), (None, False)])
def test_shorts_boundary(seconds: int | None, expected: bool) -> None:
    seed = Video("seed", "topic", "", "c", "C", duration_seconds=seconds)
    assert is_short(seed) is expected
    assert is_short(replace(seed, duration_seconds=600, tags=("#SHORTS",)))


def test_engagement_tiebreak_and_neutral_slot() -> None:
    seed = Video(
        "seed",
        "topic",
        "",
        "c",
        "C",
        duration_seconds=1000,
        view_count=1000,
        like_count=1,
        comment_count=0,
    )
    first = replace(seed, id="a", duration_seconds=810)
    hidden = replace(seed, id="b", duration_seconds=805, like_count=None)
    popular = replace(seed, id="c", duration_seconds=790, like_count=90)
    weights = (0.0, 0.0, 0.0, 1.0, 0.0)

    def order(last: Video) -> list[str]:
        return [m.id for m in rank_videos(seed, [last, first, hidden], weights)]

    assert order(popular) == ["c", "b", "a"]
    assert order(replace(popular, duration_seconds=789)) == ["a", "b", "c"]


def test_weights_are_configurable_and_validated() -> None:
    assert Settings.from_env({"YTI_VIDEO_WEIGHTS": "0,0,1,0,0"}).video_weights == (0, 0, 1, 0, 0)
    for raw in ["nan,0,1,0,0", "1,1,1,1,1", "-1,2,0,0,0", "wrong"]:
        with pytest.raises(InvalidInputError):
            Settings.from_env({"YTI_VIDEO_WEIGHTS": raw})
