"""Quota estimation, budgeting and the quota ledger (FR-7, CON-2, NFR-1, TQ-6).

How it fits together:

1. A tool states the API calls it plans to make and calls ``QuotaManager.preflight``.
   If the estimate does not fit the remaining budget, the tool fails with
   ``quota_budget_exceeded`` before any API request (FR-7.3).
2. The tool runs inside ``QuotaManager.attribute(tool_name)``. Providers call
   ``QuotaManager.record_call(method)`` immediately before every HTTP request. That
   appends a row to the ledger in one atomic step with a final budget check, so retries,
   extra pages or concurrent tool calls can never push spending past the share, and
   read-only calls can never spend the playlist reserve (NFR-1). If the row cannot be
   written, the request is not made.
3. The quota day follows Google's reset: midnight Pacific Time (FR-7.2).
4. After Google itself reports ``quotaExceeded`` (the project quota is shared, CON-2),
   further calls are refused locally until the reset instead of failing at Google.
"""

from __future__ import annotations

import contextlib
import logging
import sqlite3
import threading
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from yti_mcp.channel_similarity import MAX_CHANNEL_CANDIDATES
from yti_mcp.errors import InvalidInputError, QuotaBudgetError, QuotaExceededError, YTIError
from yti_mcp.models import PlannedCall

log = logging.getLogger(__name__)

PACIFIC = ZoneInfo("America/Los_Angeles")

# Published YouTube Data API v3 unit costs (SRS §3.3). Every method a provider calls
# must be listed here; anything else is refused.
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
RECOMMENDATION_CATEGORY_LIMIT = 2

# Worst-case API calls per tool, used for pre-flight checks and SK-1.1 workflow
# estimates. Feature owners refine their tool's entry as the feature is built.
TOOL_PLANS: dict[str, tuple[str, ...]] = {
    "get_video_details": ("videos.list", "videoCategories.list"),
    "find_similar_videos": ("videos.list", "search.list", "videos.list"),
    "find_similar_channels": (
        "channels.list",
        "playlistItems.list",
        "videos.list",  # seed profile
        "search.list",
        "search.list",
        "videos.list",
        "channels.list",  # discovery
        *(("playlistItems.list", "videos.list") * MAX_CHANNEL_CANDIDATES),
    ),
    "recommend_videos": (
        *("videos.list",) * 4,
        *("subscriptions.list",) * 4,
        "playlists.list",
        *("playlistItems.list",) * 30,
        "channels.list",
        *("search.list",) * RECOMMENDATION_CATEGORY_LIMIT,
        *("videos.list",) * 10,  # up to 5 saved-item batches and 5 candidate batches
    ),
    "analyse_engagement": (
        *("videos.list",) * 9,
        *("subscriptions.list",) * 4,
        "playlists.list",
        *("playlistItems.list",) * 10,
        "videoCategories.list",
    ),
    "build_playlist_proposal": ("search.list", "videos.list", *("channels.list",) * 50),
    "auth_status": ("channels.list",),
    "get_quota_status": (),
}

_current_tool: ContextVar[str] = ContextVar("yti_current_tool", default="unattributed")


def estimate_cost(methods: Iterable[str]) -> int:
    """Sum the published unit costs of planned API calls. Unknown methods are refused
    and logged (FR-7 error handling)."""
    total = 0
    for method in methods:
        if method not in UNIT_COSTS:
            log.error("API method %r is not in the quota cost table; call refused", method)
            raise YTIError(
                f"API method {method!r} is not in the quota cost table; refusing the call.",
                next_step="This is a bug in YTI-MCP. Please report it.",
            )
        total += UNIT_COSTS[method]
    return total


def plan_for_tool(tool: str, *, video_count: int | None = None) -> tuple[str, ...]:
    """Worst-case API calls for one tool call. ``create_playlist`` needs ``video_count``."""
    if tool == "create_playlist":
        if video_count is None:
            raise InvalidInputError(
                "create_playlist estimates need video_count.",
                details={"parameter": "planned_calls"},
            )
        return ("channels.list", "playlists.insert", *("playlistItems.insert",) * video_count)
    if tool not in TOOL_PLANS:
        raise InvalidInputError(
            f"Unknown tool {tool!r} in planned_calls.",
            next_step=f"Use one of: {', '.join(sorted([*TOOL_PLANS, 'create_playlist']))}.",
            details={"parameter": "planned_calls"},
        )
    return TOOL_PLANS[tool]


def planned_methods(planned: Iterable[PlannedCall]) -> list[str]:
    """Flatten planned tool calls into the API calls they may make."""
    return [m for p in planned for m in plan_for_tool(p.tool, video_count=p.video_count)]


def estimate_planned_calls(planned: Iterable[PlannedCall]) -> int:
    return estimate_cost(planned_methods(planned))


@dataclass(frozen=True)
class PlanCheck:
    """Whether a set of planned API calls fits today's budget."""

    fits: bool
    needed: int
    available: int
    read_units: int
    write_units: int
    limited_by_reserve: bool  # True when the reads, not the total, are what do not fit


class QuotaLedger:
    """Append-only record of every API request's cost (FR-7.2). SQLite, WAL mode.

    The connection runs in autocommit mode and writes use ``BEGIN IMMEDIATE``, so the
    budget check and the insert are atomic even when several processes share the file.
    """

    def __init__(self, path: Path | str) -> None:
        self._lock = threading.Lock()
        target = str(path)
        if target != ":memory:":
            Path(target).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(
            target, check_same_thread=False, isolation_level=None, timeout=5.0
        )
        with self._lock:
            if target != ":memory:":
                self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS quota_ledger (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    recorded_at TEXT NOT NULL,
                    quota_day TEXT NOT NULL,
                    tool TEXT NOT NULL,
                    method TEXT NOT NULL,
                    units INTEGER NOT NULL CHECK (units >= 0)
                );
                CREATE INDEX IF NOT EXISTS quota_ledger_day ON quota_ledger (quota_day);
                CREATE TRIGGER IF NOT EXISTS quota_ledger_no_update
                    BEFORE UPDATE ON quota_ledger
                    BEGIN SELECT RAISE(ABORT, 'quota_ledger is append-only'); END;
                CREATE TRIGGER IF NOT EXISTS quota_ledger_no_delete
                    BEFORE DELETE ON quota_ledger
                    BEGIN SELECT RAISE(ABORT, 'quota_ledger is append-only'); END;
                """
            )

    def append(
        self,
        *,
        recorded_at: str,
        quota_day: str,
        tool: str,
        method: str,
        units: int,
        limit: int | None = None,
    ) -> bool:
        """Append one row. With ``limit``, append only if the day's total stays within it,
        and return False (writing nothing) otherwise. Check and insert are atomic."""
        with self._lock:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                if limit is not None:
                    used = self._conn.execute(
                        "SELECT COALESCE(SUM(units), 0) FROM quota_ledger WHERE quota_day = ?",
                        (quota_day,),
                    ).fetchone()[0]
                    if used + units > limit:
                        self._conn.execute("ROLLBACK")
                        return False
                self._conn.execute(
                    "INSERT INTO quota_ledger (recorded_at, quota_day, tool, method, units) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (recorded_at, quota_day, tool, method, units),
                )
                self._conn.execute("COMMIT")
            except BaseException:
                with contextlib.suppress(sqlite3.Error):
                    self._conn.execute("ROLLBACK")
                raise
        return True

    def used_on(self, quota_day: str) -> int:
        rows = self._query(
            "SELECT COALESCE(SUM(units), 0) FROM quota_ledger WHERE quota_day = ?", (quota_day,)
        )
        return int(rows[0][0])

    def by_tool(self, quota_day: str) -> dict[str, int]:
        rows = self._query(
            "SELECT tool, SUM(units) FROM quota_ledger WHERE quota_day = ? "
            "GROUP BY tool ORDER BY tool",
            (quota_day,),
        )
        return {tool: int(units) for tool, units in rows}

    def _query(self, sql: str, params: tuple[Any, ...]) -> list[Any]:
        """Read the ledger. If it cannot be read, refuse rather than guess (FR-7.3)."""
        try:
            with self._lock:
                return self._conn.execute(sql, params).fetchall()
        except sqlite3.Error as exc:
            log.error("Quota ledger read failed: %s", exc)
            raise YTIError(
                "Could not read the quota ledger, so no YouTube request was made.",
                next_step="Check that the YTI data directory is readable, then try again.",
            ) from exc

    def close(self) -> None:
        with self._lock:
            self._conn.close()


class QuotaManager:
    def __init__(
        self,
        ledger: QuotaLedger,
        *,
        daily_share: int = 2000,
        playlist_reserve: int = 1000,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        if daily_share < 0 or playlist_reserve < 0:
            raise ValueError("daily_share and playlist_reserve must be non-negative")
        self.ledger = ledger
        self.daily_share = daily_share
        self.playlist_reserve = playlist_reserve
        self._clock = clock
        self._exhausted_day: str | None = None

    # --- Time ------------------------------------------------------------------

    def quota_day(self) -> str:
        return self._clock().astimezone(PACIFIC).date().isoformat()

    def next_reset(self) -> datetime:
        local = self._clock().astimezone(PACIFIC)
        midnight = datetime.combine(local.date() + timedelta(days=1), time(0), tzinfo=PACIFIC)
        return midnight.astimezone(UTC)

    # --- Budget ----------------------------------------------------------------

    def used_today(self) -> int:
        return self.ledger.used_on(self.quota_day())

    def remaining(self) -> int:
        return max(self.daily_share - self.used_today(), 0)

    def available_for(self, *, write: bool) -> int:
        remaining = self.remaining()
        return remaining if write else max(remaining - self.playlist_reserve, 0)

    def evaluate(self, methods: Iterable[str]) -> PlanCheck:
        """Check planned calls against the budget. Reads must fit outside the playlist
        reserve, and reads plus writes must fit in what remains (FR-7.3, FR-7.4)."""
        planned = list(methods)
        read_units = estimate_cost(m for m in planned if m not in WRITE_METHODS)
        write_units = estimate_cost(m for m in planned if m in WRITE_METHODS)
        remaining = self.remaining()
        read_available = max(remaining - self.playlist_reserve, 0)
        if read_units > read_available:
            return PlanCheck(
                False, read_units + write_units, read_available, read_units, write_units, True
            )
        fits = read_units + write_units <= remaining
        return PlanCheck(fits, read_units + write_units, remaining, read_units, write_units, False)

    def preflight(self, methods: Iterable[str], *, tool: str) -> int:
        """Reject the workflow before any API call if it cannot finish (FR-7.3)."""
        self.ensure_not_exhausted()
        check = self.evaluate(methods)
        if not check.fits:
            scope = (
                " for read-only work (the playlist reserve is kept back)"
                if check.limited_by_reserve
                else ""
            )
            raise QuotaBudgetError(
                f"{tool} needs up to {check.needed} quota units but only {check.available} "
                f"remain{scope}.",
                details={
                    "tool": tool,
                    "needed": check.needed,
                    "available": check.available,
                    "resets_at": self.next_reset().isoformat(),
                },
            )
        return check.needed

    # --- Google-reported exhaustion (shared project quota, CON-2) ---------------

    def mark_exhausted(self) -> None:
        """Google reported ``quotaExceeded``: refuse further calls until the reset."""
        self._exhausted_day = self.quota_day()

    def ensure_not_exhausted(self) -> None:
        if self._exhausted_day is not None and self._exhausted_day == self.quota_day():
            raise QuotaExceededError(
                "YouTube reported earlier today that the project's daily quota is used up.",
                details={"resets_at": self.next_reset().isoformat()},
            )

    # --- Recording -------------------------------------------------------------

    @contextmanager
    def attribute(self, tool: str) -> Iterator[None]:
        """Attribute API calls made inside the block to ``tool`` in the ledger."""
        token = _current_tool.set(tool)
        try:
            yield
        finally:
            _current_tool.reset(token)

    def record_call(self, method: str) -> None:
        """Called by providers immediately before each HTTP request (FR-7.2).

        Raises, so the request is never sent, if the method is unknown, the ledger
        cannot be written, or the call would take spending past the share (reads may not
        touch the playlist reserve).
        """
        units = estimate_cost([method])
        write = method in WRITE_METHODS
        limit = self.daily_share if write else max(self.daily_share - self.playlist_reserve, 0)
        now = self._clock()
        day = now.astimezone(PACIFIC).date().isoformat()
        try:
            recorded = self.ledger.append(
                recorded_at=now.astimezone(UTC).isoformat(),
                quota_day=day,
                tool=_current_tool.get(),
                method=method,
                units=units,
                limit=limit,
            )
        except sqlite3.Error as exc:
            log.error("Quota ledger write failed: %s", exc)
            raise YTIError(
                "Could not record quota use, so the YouTube request was not made.",
                next_step="Check that the YTI data directory is writable, then try again.",
            ) from exc
        if not recorded:
            scope = "" if write else " outside the playlist reserve"
            raise QuotaBudgetError(
                f"Stopped before {method}: today's quota share{scope} is used up.",
                details={
                    "tool": _current_tool.get(),
                    "needed": units,
                    "resets_at": self.next_reset().isoformat(),
                },
            )

    def status(self) -> dict[str, Any]:
        day = self.quota_day()
        used = self.ledger.used_on(day)
        remaining = max(self.daily_share - used, 0)
        return {
            "quota_day": day,
            "daily_share": self.daily_share,
            "used": used,
            "remaining": remaining,
            "reserved_for_playlists": min(self.playlist_reserve, remaining),
            "available_for_read_only": max(remaining - self.playlist_reserve, 0),
            "resets_at": self.next_reset().isoformat(),
            "exhausted_at_google": self._exhausted_day == day,
            "used_by_tool": self.ledger.by_tool(day),
        }
