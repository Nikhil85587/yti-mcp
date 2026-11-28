"""FR-4: reporting with explicit activity dates and list-only calls."""

from collections import Counter
from dataclasses import dataclass
from statistics import mean, median
from typing import Any

from yti_mcp.app import AppContext
from yti_mcp.models import Period, ToolResult
from yti_mcp.personal_library import read_library
from yti_mcp.quota import plan_for_tool
from yti_mcp.tools.common import UNTRUSTED_NOTE


@dataclass
class Activity:
    source: str
    timestamp: str | None
    channel: str
    category: str | None = None
    duration: int | None = None


def shares(labels: list[str]) -> dict[str, dict[str, float]]:
    return {
        k: {"count": n, "percent": 100 * n / len(labels)} for k, n in Counter(labels).most_common()
    }


def snapshot(events: list[Activity]) -> dict[str, Any]:
    durations = [e.duration for e in events if e.duration is not None]
    return {
        "count": len(events),
        "summary": "Activity found" if events else "No activity in this period",
        "channels": shares([e.channel for e in events if e.channel]),
        "categories": shares([e.category for e in events if e.category]),
        "duration_buckets": shares(
            ["under_4" if d < 240 else "4_to_20" if d <= 1200 else "over_20" for d in durations]
        ),
        "median_seconds": median(durations) if durations else None,
        "mean_seconds": mean(durations) if durations else None,
    }


def analyse(ctx: AppContext, a: Period | None, b: Period | None) -> ToolResult:
    ctx.quota.preflight(plan_for_tool("analyse_engagement"), tool="analyse_engagement")
    library = read_library(ctx.provider)
    events = [
        Activity("subscription_date", s.subscribed_at, s.channel_id) for s in library.subscriptions
    ]
    for video in library.likes:
        events.append(
            Activity(
                "video_publish_date",
                video.published_at,
                video.channel_id,
                ctx.category_name(video.category_id),
                video.duration_seconds,
            )
        )
    for item in library.additions:
        v = library.videos.get(item.video_id)
        events.append(
            Activity(
                "playlist_item_added_date",
                item.added_at,
                v.channel_id if v else "",
                ctx.category_name(v.category_id) if v else None,
                v.duration_seconds if v else None,
            )
        )
    report = snapshot(events)
    report["monthly_trends"] = {
        source: dict(
            sorted(
                Counter(
                    e.timestamp[:7] for e in events if e.timestamp and e.source == source
                ).items()
            )
        )
        for source in ("subscription_date", "video_publish_date", "playlist_item_added_date")
    }
    if a and b:
        first, second = [
            snapshot(
                [
                    e
                    for e in events
                    if e.timestamp and p.start.isoformat() <= e.timestamp[:10] <= p.end.isoformat()
                ]
            )
            for p in (a, b)
        ]
        delta: dict[str, Any] = {"count": second["count"] - first["count"]}
        for metric in ("categories", "duration_buckets"):
            delta[metric + "_percentage_points"] = {
                k: second[metric].get(k, {}).get("percent", 0)
                - first[metric].get(k, {}).get("percent", 0)
                for k in sorted(first[metric].keys() | second[metric].keys())
            }
        report["comparison"] = {"period_a": first, "period_b": second, "change": delta}
    report["untrusted_note"] = UNTRUSTED_NOTE
    return ToolResult(report, f"Analysed {len(events)} sampled activities.")
