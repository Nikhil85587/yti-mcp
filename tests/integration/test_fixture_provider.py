"""TQ-2: the fixture provider behaves like the live provider where tests rely on it."""

from pathlib import Path

import pytest

from yti_mcp.errors import AuthRequiredError, QuotaExceededError
from yti_mcp.providers import FixtureProvider


def test_get_videos_keeps_order_dedupes_and_drops_missing(fixtures_dir: Path) -> None:
    p = FixtureProvider(fixtures_dir)
    videos = p.get_videos(["fixtureVid2", "doesNotExis", "fixtureVid1", "fixtureVid2"])
    assert [v.id for v in videos] == ["fixtureVid2", "fixtureVid1"]
    assert p.calls == ["videos.list"]


def test_private_video_is_not_returned(fixtures_dir: Path) -> None:
    assert FixtureProvider(fixtures_dir).get_videos(["fixturePriv"]) == []


def test_ids_are_batched_fifty_per_request(fixtures_dir: Path) -> None:
    p = FixtureProvider(fixtures_dir)
    p.get_videos([f"id{i:09d}" for i in range(120)])
    assert p.calls == ["videos.list"] * 3


def test_every_request_reports_to_hook(fixtures_dir: Path) -> None:
    seen: list[str] = []
    p = FixtureProvider(fixtures_dir, on_call=seen.append)
    p.search_videos("dynamic programming")
    p.list_video_categories("IN")
    assert seen == ["search.list", "videoCategories.list"]


def test_resolve_handle_case_insensitive(fixtures_dir: Path) -> None:
    channel = FixtureProvider(fixtures_dir).resolve_handle("@FixtureChannelOne")
    assert channel is not None
    assert channel.id == "UCfixtureChannelOne00001"
    assert channel.uploads_playlist_id == "UUfixtureChannelOne00001"


def test_uploads_playlist(fixtures_dir: Path) -> None:
    items = FixtureProvider(fixtures_dir).list_playlist_items("UUfixtureChannelOne00001")
    assert [i.video_id for i in items] == ["fixtureVid2", "fixtureVid1"]


def test_search_filters_by_category(fixtures_dir: Path) -> None:
    hits = FixtureProvider(fixtures_dir).search_videos("algorithms", category_id="28")
    assert hits == ["fixtureVid3"]


def test_signed_out_user_methods_raise_without_calling(fixtures_dir: Path) -> None:
    p = FixtureProvider(fixtures_dir, signed_in=False)
    with pytest.raises(AuthRequiredError):
        p.list_liked_videos()
    assert p.calls == []


def test_signed_in_user_data(fixtures_dir: Path) -> None:
    p = FixtureProvider(fixtures_dir)
    assert [v.id for v in p.list_liked_videos()] == ["fixtureVid1", "fixtureVid3"]
    assert [s.channel_title for s in p.list_subscriptions()] == [
        "Fixture Channel One",
        "Fixture Channel Two",
    ]
    assert p.list_my_playlists()[0].item_count == 2
    me = p.get_my_channel()
    assert me is not None and me.handle == "@testuser"


def test_writes_are_recorded_in_memory(fixtures_dir: Path) -> None:
    p = FixtureProvider(fixtures_dir)
    pid = p.insert_playlist("DP", "", "private")
    p.insert_playlist_item(pid, "fixtureVid1", 0)
    p.insert_playlist_item(pid, "fixtureVid2", 1)
    assert p.created_playlists[pid] == ["fixtureVid1", "fixtureVid2"]
    assert p.calls == ["playlists.insert", "playlistItems.insert", "playlistItems.insert"]


def test_injected_failure_is_raised_after_the_call_is_counted(fixtures_dir: Path) -> None:
    p = FixtureProvider(fixtures_dir, failures={"search.list": QuotaExceededError("boom")})
    with pytest.raises(QuotaExceededError):
        p.search_videos("anything")
    assert p.calls == ["search.list"]


def test_ids_cannot_escape_the_fixtures_folder(fixtures_dir: Path) -> None:
    p = FixtureProvider(fixtures_dir)
    assert p.list_playlist_items("../../conftest") == []
    assert p.get_channels(["../handles"]) == []


def test_search_honours_video_duration(fixtures_dir: Path) -> None:
    p = FixtureProvider(fixtures_dir)
    assert "fixtureShrt" in p.search_videos("dynamic programming", video_duration="short")
    assert "fixtureVid1" not in p.search_videos("dynamic programming", video_duration="short")
    assert p.search_videos("graph", video_duration="long") == ["fixtureVid3"]
