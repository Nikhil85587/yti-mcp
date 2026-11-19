"""TQ-2: provider interface with the fixture provider."""

from pathlib import Path

from yti_mcp.providers import FixtureProvider


def test_fixture_provider_returns_known_video(fixtures_dir: Path) -> None:
    provider = FixtureProvider(fixtures_dir)
    items = provider.get_videos(["fixtureVid1"])
    assert len(items) == 1
    assert items[0]["snippet"]["title"].startswith("Dynamic Programming")


def test_fixture_provider_omits_unknown_video(fixtures_dir: Path) -> None:
    assert FixtureProvider(fixtures_dir).get_videos(["doesNotExis"]) == []
