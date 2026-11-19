"""Quota estimation and budgeting (FR-7, TQ-6).

Unit costs are the published YouTube Data API v3 costs (SRS Section 3.3).
The persistent SQLite ledger is a later task; this module holds the pure logic.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from yti_mcp.errors import QuotaBudgetError

UNIT_COSTS: dict[str, int] = {
    "videos.list": 1,
    "channels.list": 1,
    "search.list": 100,
    "playlistItems.list": 1,
    "playlists.list": 1,
    "subscriptions.list": 1,
    "videoCategories.list": 1,
    "playlists.insert": 50,
    "playlistItems.insert": 50,
}

WRITE_METHODS = frozenset({"playlists.insert", "playlistItems.insert"})


def estimate_cost(calls: Iterable[str]) -> int:
    """Sum the unit cost of planned API calls. Unknown methods are refused (FR-7)."""
    total = 0
    for method in calls:
        if method not in UNIT_COSTS:
            raise QuotaBudgetError(
                f"API method {method!r} is not in the cost table; call refused.",
                next_step="Add the method and its published unit cost to UNIT_COSTS.",
            )
        total += UNIT_COSTS[method]
    return total


@dataclass
class QuotaBudget:
    daily_share: int = 2000
    playlist_reserve: int = 1000
    used: int = 0

    @property
    def remaining(self) -> int:
        return max(self.daily_share - self.used, 0)

    def available_for(self, *, write: bool) -> int:
        """Read-only work cannot spend the playlist reserve (FR-7.4, NFR-1)."""
        return self.remaining if write else max(self.remaining - self.playlist_reserve, 0)

    def ensure_affordable(self, calls: Iterable[str]) -> int:
        """Reject a workflow before any API call if it would exceed the budget (FR-7.3)."""
        planned = list(calls)
        cost = estimate_cost(planned)
        write = any(c in WRITE_METHODS for c in planned)
        available = self.available_for(write=write)
        if cost > available:
            scope = "" if write else " for read-only work"
            raise QuotaBudgetError(
                f"This needs {cost} quota units but only {available} remain{scope}.",
                next_step="Wait for the daily reset (midnight Pacific Time) or narrow the request.",
            )
        return cost

    def record(self, calls: Iterable[str]) -> None:
        self.used += estimate_cost(calls)

    def status(self) -> dict[str, int]:
        return {
            "daily_share": self.daily_share,
            "used": self.used,
            "remaining": self.remaining,
            "reserved_for_playlists": min(self.playlist_reserve, self.remaining),
        }
