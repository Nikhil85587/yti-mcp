"""TQ-1: settings come from the environment and are validated."""

import pytest

from yti_mcp.config import Settings
from yti_mcp.errors import InvalidInputError


def test_defaults() -> None:
    s = Settings.from_env({})
    assert s.provider == "fixture"
    assert s.daily_share == 2000
    assert s.playlist_reserve == 1000
    assert s.api_key is None
    assert not s.persistent_cache


def test_persistent_cache_is_opt_in() -> None:
    assert Settings.from_env({"YTI_PERSISTENT_CACHE": "1"}).persistent_cache
    with pytest.raises(InvalidInputError, match="YTI_PERSISTENT_CACHE"):
        Settings.from_env({"YTI_PERSISTENT_CACHE": "yes"})


def test_reads_environment() -> None:
    s = Settings.from_env(
        {"YTI_PROVIDER": "LIVE", "YTI_DAILY_SHARE": "1500", "YTI_REGION": "us", "YTI_API_KEY": "k"}
    )
    assert (s.provider, s.daily_share, s.region, s.api_key) == ("live", 1500, "US", "k")


def test_api_key_is_not_in_repr() -> None:
    assert "secret-key" not in repr(Settings.from_env({"YTI_API_KEY": "secret-key"}))


@pytest.mark.parametrize(
    "env",
    [{"YTI_PROVIDER": "scraper"}, {"YTI_DAILY_SHARE": "lots"}, {"YTI_PLAYLIST_RESERVE": "-5"}],
)
def test_rejects_bad_values(env: dict[str, str]) -> None:
    with pytest.raises(InvalidInputError):
        Settings.from_env(env)


# --- Regressions found in review (TQ-8) ----------------------------------------------


@pytest.mark.parametrize(
    "env",
    [
        {"YTI_DAILY_SHARE": "10001"},  # CON-2: more than the whole project quota
        {"YTI_DAILY_SHARE": "500", "YTI_PLAYLIST_RESERVE": "1000"},  # reads could never run
        {"YTI_REGION": "India"},
        {"YTI_REGION": "1N"},
    ],
)
def test_rejects_impossible_budgets_and_regions(env: dict[str, str]) -> None:
    with pytest.raises(InvalidInputError) as err:
        Settings.from_env(env)
    assert "environment variable" in err.value.next_step


def test_reserve_may_equal_share() -> None:
    s = Settings.from_env({"YTI_DAILY_SHARE": "1000", "YTI_PLAYLIST_RESERVE": "1000"})
    assert s.daily_share == s.playlist_reserve == 1000


def test_home_directory_is_expanded_and_key_trimmed() -> None:
    s = Settings.from_env({"YTI_DATA_DIR": "~/yti-test", "YTI_API_KEY": "  key  "})
    assert "~" not in str(s.data_dir)
    assert s.api_key == "key"
    assert Settings.from_env({"YTI_API_KEY": "   "}).api_key is None


def test_ledger_and_cache_are_separate_files() -> None:
    s = Settings.from_env({})
    assert s.ledger_path != s.db_path
    assert s.ledger_path.parent == s.db_path.parent == s.data_dir
