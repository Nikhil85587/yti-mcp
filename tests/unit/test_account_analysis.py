"""FR-3 and FR-4 unit checks for profile scores and duration boundaries."""

import pytest

from yti_mcp.engagement import Activity, snapshot
from yti_mcp.recommendations import centroid_scores


def test_centroid_prefers_profile_terms_and_scores_unknown_text_as_zero() -> None:
    matching, partial, unrelated = centroid_scores(
        ["graph traversal", "graph algorithms"],
        ["graph traversal algorithms", "graph", "baking bread"],
    )
    assert matching > partial > unrelated == 0


def test_activity_snapshot_counts_duration_boundaries_and_unknowns() -> None:
    report = snapshot(
        [
            Activity("video_publish_date", "2025-03-14", "channel-a", "Education", duration)
            for duration in (239, 240, 1200, 1201, None)
        ]
    )
    assert report["count"] == 5
    assert report["duration_buckets"] == {
        "under_4": {"count": 1, "percent": 25.0},
        "4_to_20": {"count": 2, "percent": 50.0},
        "over_20": {"count": 1, "percent": 25.0},
    }
    assert report["mean_seconds"] == pytest.approx(720)
    assert report["median_seconds"] == 720
