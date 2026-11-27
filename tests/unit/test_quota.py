"""TQ-1 / TQ-6: quota estimation, budget, reserve and ledger (FR-7, CON-2, NFR-1)."""

import logging
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import pytest

from yti_mcp.errors import InvalidInputError, QuotaBudgetError, QuotaExceededError, YTIError
from yti_mcp.models import PlannedCall
from yti_mcp.quota import (
    QuotaLedger,
    QuotaManager,
    estimate_cost,
    estimate_planned_calls,
    plan_for_tool,
)


def manager(used: int = 0, **kwargs: object) -> QuotaManager:
    m = QuotaManager(QuotaLedger(":memory:"), **kwargs)  # type: ignore[arg-type]
    for _ in range(used):
        m.record_call("videos.list")
    return m


def test_estimate_uses_published_costs() -> None:
    assert estimate_cost(["search.list", "videos.list", "videos.list"]) == 102
    assert estimate_cost(["playlists.insert"] + ["playlistItems.insert"] * 3) == 200
    assert estimate_cost([]) == 0


def test_unknown_method_is_refused() -> None:
    with pytest.raises(YTIError):
        estimate_cost(["videos.delete"])


def test_create_playlist_plan_scales_with_videos() -> None:
    assert estimate_cost(plan_for_tool("create_playlist", video_count=19)) == 1000
    with pytest.raises(InvalidInputError):
        plan_for_tool("create_playlist")
    with pytest.raises(InvalidInputError):
        plan_for_tool("delete_everything")


def test_nineteen_video_playlist_fits_exactly_in_reserve() -> None:
    """FR-5.2: 19 videos is the most the 1,000-unit reserve can create."""
    m = manager(used=1000, daily_share=2000, playlist_reserve=1000)
    m.preflight(plan_for_tool("create_playlist", video_count=19), tool="create_playlist")
    with pytest.raises(QuotaBudgetError):
        m.preflight(plan_for_tool("create_playlist", video_count=20), tool="create_playlist")


def test_estimate_planned_calls() -> None:
    planned = [PlannedCall(tool="get_video_details"), PlannedCall(tool="find_similar_videos")]
    assert estimate_planned_calls(planned) == 2 + 102


def test_over_budget_workflow_is_rejected_and_nothing_is_recorded() -> None:
    m = manager(used=950, daily_share=2000, playlist_reserve=1000)
    with pytest.raises(QuotaBudgetError) as err:
        m.preflight(["search.list"], tool="find_similar_videos")
    assert err.value.details["needed"] == 100
    assert err.value.details["available"] == 50
    assert "resets_at" in err.value.details
    assert m.used_today() == 950


def test_read_only_work_cannot_spend_playlist_reserve() -> None:
    m = manager(used=900, daily_share=2000, playlist_reserve=1000)
    assert m.available_for(write=False) == 100
    assert m.available_for(write=True) == 1100
    m.preflight(["playlists.insert", "playlistItems.insert"], tool="create_playlist")


def test_record_attributes_calls_to_tool() -> None:
    m = manager()
    with m.attribute("get_video_details"):
        m.record_call("videos.list")
    m.record_call("search.list")
    assert m.status()["used_by_tool"] == {"get_video_details": 1, "unattributed": 100}
    assert m.status()["used"] == 101


def test_status_fields() -> None:
    s = manager(used=10, daily_share=2000, playlist_reserve=1000).status()
    assert s["remaining"] == 1990
    assert s["reserved_for_playlists"] == 1000
    assert s["available_for_read_only"] == 990


def test_quota_day_follows_pacific_midnight() -> None:
    clock = {"now": datetime(2026, 11, 26, 7, 59, tzinfo=UTC)}  # 23:59 PST on 25 Nov
    m = QuotaManager(QuotaLedger(":memory:"), clock=lambda: clock["now"])
    m.record_call("search.list")
    assert m.quota_day() == "2026-11-25"
    assert m.used_today() == 100
    assert m.next_reset() == datetime(2026, 11, 26, 8, 0, tzinfo=UTC)

    clock["now"] = datetime(2026, 11, 26, 8, 1, tzinfo=UTC)  # 00:01 PST on 26 Nov
    assert m.quota_day() == "2026-11-26"
    assert m.used_today() == 0


def test_ledger_is_append_only() -> None:
    ledger = QuotaLedger(":memory:")
    ledger.append(recorded_at="t", quota_day="2026-11-26", tool="x", method="videos.list", units=1)
    with pytest.raises(sqlite3.DatabaseError):
        ledger._conn.execute("UPDATE quota_ledger SET units = 0")
    with pytest.raises(sqlite3.DatabaseError):
        ledger._conn.execute("DELETE FROM quota_ledger")


def test_ledger_persists_to_disk(tmp_path: Path) -> None:
    path = tmp_path / "data" / "yti.sqlite3"
    first = QuotaLedger(path)
    first.append(recorded_at="t", quota_day="d", tool="x", method="search.list", units=100)
    first.close()
    assert QuotaLedger(path).used_on("d") == 100


def test_ledger_write_failure_blocks_the_call() -> None:
    m = manager()
    m.ledger.close()
    with pytest.raises(YTIError) as err:
        m.record_call("videos.list")
    assert "not made" in err.value.message


def test_negative_budget_settings_rejected() -> None:
    with pytest.raises(ValueError):
        QuotaManager(QuotaLedger(":memory:"), daily_share=-1)


# --- Regressions found in review (TQ-8) ----------------------------------------------


def test_unknown_method_is_logged(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.ERROR), pytest.raises(YTIError):
        estimate_cost(["comments.delete"])
    assert "comments.delete" in caplog.text


def test_mixed_plan_cannot_spend_reserve_on_reads() -> None:
    """Regression: a plan with any write was checked against the whole remaining budget,
    so its reads could dip into the playlist reserve (FR-7.4)."""
    m = manager(used=900, daily_share=2000, playlist_reserve=1000)  # 100 left for reads
    plan = ["search.list", "videos.list", "playlists.insert"]  # reads 101 + writes 50
    check = m.evaluate(plan)
    assert check.fits is False
    assert check.limited_by_reserve is True
    with pytest.raises(QuotaBudgetError) as err:
        m.preflight(plan, tool="video_to_playlist")
    assert err.value.details["available"] == 100


def test_mixed_plan_that_fits() -> None:
    m = manager(used=0, daily_share=2000, playlist_reserve=1000)
    check = m.evaluate(["search.list", "videos.list", "playlists.insert"])
    assert (check.fits, check.read_units, check.write_units) == (True, 101, 50)


def test_reads_beyond_preflight_cannot_spend_reserve() -> None:
    """Retries or extra pages after pre-flight must still stop at the reserve (NFR-1)."""
    m = manager(used=1000, daily_share=2000, playlist_reserve=1000)
    with pytest.raises(QuotaBudgetError):
        m.record_call("videos.list")
    assert m.used_today() == 1000  # nothing recorded, so the request was not sent
    m.record_call("playlists.insert")  # writes may use the reserve
    assert m.used_today() == 1050


def test_writes_cannot_exceed_daily_share() -> None:
    m = QuotaManager(QuotaLedger(":memory:"), daily_share=100, playlist_reserve=100)
    m.record_call("playlists.insert")
    m.record_call("playlistItems.insert")
    with pytest.raises(QuotaBudgetError):
        m.record_call("playlistItems.insert")
    assert m.used_today() == 100


def test_concurrent_calls_cannot_overspend() -> None:
    """Tool calls run in worker threads; both may pass pre-flight at once."""
    m = QuotaManager(QuotaLedger(":memory:"), daily_share=1100, playlist_reserve=1000)

    def attempt(_: int) -> bool:
        try:
            m.record_call("videos.list")
            return True
        except QuotaBudgetError:
            return False

    with ThreadPoolExecutor(max_workers=16) as pool:
        recorded = sum(pool.map(attempt, range(400)))
    assert recorded == 100
    assert m.used_today() == 100


def test_two_processes_sharing_the_ledger_file_cannot_overspend(tmp_path: Path) -> None:
    path = tmp_path / "quota-ledger.sqlite3"
    first = QuotaManager(QuotaLedger(path), daily_share=1010, playlist_reserve=1000)
    second = QuotaManager(QuotaLedger(path), daily_share=1010, playlist_reserve=1000)
    recorded = 0
    for i in range(30):
        try:
            (first if i % 2 else second).record_call("videos.list")
            recorded += 1
        except QuotaBudgetError:
            pass
    assert recorded == 10
    assert first.used_today() == second.used_today() == 10


def test_google_quota_exhaustion_blocks_until_reset() -> None:
    clock = {"now": datetime(2026, 11, 26, 18, 0, tzinfo=UTC)}  # 10:00 PST
    m = QuotaManager(QuotaLedger(":memory:"), clock=lambda: clock["now"])
    m.mark_exhausted()
    with pytest.raises(QuotaExceededError) as err:
        m.preflight(["videos.list"], tool="get_video_details")
    assert err.value.details["resets_at"] == "2026-11-27T08:00:00+00:00"
    assert m.status()["exhausted_at_google"] is True

    clock["now"] = datetime(2026, 11, 27, 8, 1, tzinfo=UTC)  # after midnight PST
    m.preflight(["videos.list"], tool="get_video_details")
    assert m.status()["exhausted_at_google"] is False
