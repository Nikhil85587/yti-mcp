"""FR-8: video summary data (``get_video_details``)."""

from __future__ import annotations

from dataclasses import asdict

from yti_mcp.app import AppContext
from yti_mcp.errors import QuotaExceededError, VideoUnavailableError, YTIError
from yti_mcp.models import ToolResult
from yti_mcp.parsing import extract_video_id, parse_chapters
from yti_mcp.tools.common import UNTRUSTED_NOTE, format_duration, tool_handler

NAME = "get_video_details"

SUMMARY_GUIDANCE = (
    "This is metadata only (title, description, tags, chapters, counts). It does not "
    "include the video's audio or captions. Label any summary you write as "
    "'based on the video's metadata' (FR-8.2)."
)


@tool_handler(NAME)
def get_video_details(ctx: AppContext, video: str) -> ToolResult:
    video_id = extract_video_id(video)  # validate first: bad input costs nothing

    plan = ["videos.list"]
    if not ctx.categories_cached:
        plan.append("videoCategories.list")
    ctx.quota.preflight(plan, tool=NAME)

    found = ctx.provider.get_videos([video_id])
    if not found:
        raise VideoUnavailableError(f"Video {video_id} is private, deleted or unavailable.")
    v = found[0]

    warnings: list[str] = []
    if v.live_broadcast_content in ("live", "upcoming"):
        warnings.append(f"This is a {v.live_broadcast_content} stream; its duration is not final.")
    elif v.duration_seconds is None:
        warnings.append("The video's duration could not be read.")
    if v.like_count is None:
        warnings.append("The like count is hidden.")
    if not v.tags:
        warnings.append("The video has no tags.")

    # The category name is optional: the video data is already fetched, so a failed
    # lookup becomes a warning rather than failing the whole tool.
    try:
        category_name = ctx.category_name(v.category_id)
    except YTIError as exc:
        if isinstance(exc, QuotaExceededError):
            ctx.quota.mark_exhausted()
        category_name = None
        warnings.append("The category name could not be loaded.")

    data = {
        "video": {
            **v.to_dict(),
            "category_name": category_name,
            "chapters": [asdict(c) for c in parse_chapters(v.description)],
        },
        "metadata_only": True,
        "summary_guidance": SUMMARY_GUIDANCE,
        "untrusted_fields": ["title", "description", "tags", "channel_title", "chapters"],
        "untrusted_note": UNTRUSTED_NOTE,
    }
    views = f"{v.view_count:,} views" if v.view_count is not None else "views hidden"
    summary = f'"{v.title}" by {v.channel_title} ({format_duration(v.duration_seconds)}, {views})'
    return ToolResult(data=data, summary=summary, warnings=warnings)
