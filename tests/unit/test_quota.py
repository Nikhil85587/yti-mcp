"""TQ-1 / TQ-6: quota estimation and pre-call budget rejection (FR-7)."""

import pytest

from yti_mcp.errors import QuotaBudgetError
from yti_mcp.quota import QuotaBudget, estimate_cost


def test_estimate_uses_published_costs() -> None:
    assert estimate_cost(["search.list", "videos.list", "videos.list"]) == 102
    assert estimate_cost(["playlists.insert"] + ["playlistItems.insert"] * 3) == 200


def test_unknown_method_is_refused() -> None:
    with pytest.raises(QuotaBudgetError):
        estimate_cost(["videos.delete"])


def test_workflow_over_budget_is_rejected_before_any_call() -> None:
    budget = QuotaBudget(daily_share=2000, playlist_reserve=1000, used=950)
    with pytest.raises(QuotaBudgetError):
        budget.ensure_affordable(["search.list"])  # 100 > 50 available for reads
    assert budget.used == 950  # nothing was spent


def test_read_only_work_cannot_spend_playlist_reserve() -> None:
    budget = QuotaBudget(daily_share=2000, playlist_reserve=1000, used=900)
    assert budget.available_for(write=False) == 100
    assert budget.available_for(write=True) == 1100
    budget.ensure_affordable(["playlists.insert", "playlistItems.insert"])


def test_record_and_status() -> None:
    budget = QuotaBudget(daily_share=2000, playlist_reserve=1000)
    budget.record(["search.list", "videos.list"])
    assert budget.status() == {
        "daily_share": 2000,
        "used": 101,
        "remaining": 1899,
        "reserved_for_playlists": 1000,
    }
