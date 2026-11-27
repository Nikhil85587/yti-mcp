"""Tools whose interface is frozen but whose feature is owned by another issue.

Each stub validates its input exactly as the finished tool will (so the contract is
testable now), then returns ``not_implemented`` naming the tracking issue. Feature
owners replace the body; the signature and validation stay.
"""

from __future__ import annotations

from yti_mcp.app import AppContext
from yti_mcp.errors import InvalidInputError, NotImplementedYetError
from yti_mcp.models import Period, PlaylistConstraints, ToolResult
from yti_mcp.parsing import extract_video_id, parse_channel_ref
from yti_mcp.tools.common import check_limit, tool_handler


def _todo(feature: str, issue: int) -> NotImplementedYetError:
    return NotImplementedYetError(
        f"{feature} is not implemented yet.",
        details={"issue": f"#{issue}"},
    )


@tool_handler("find_similar_videos")
def find_similar_videos(
    ctx: AppContext, video: str, limit: int = 10, include_shorts: bool = False
) -> ToolResult:
    extract_video_id(video)
    check_limit(limit)
    raise _todo("find_similar_videos (FR-1)", 8)


@tool_handler("find_similar_channels")
def find_similar_channels(ctx: AppContext, channel: str, limit: int = 10) -> ToolResult:
    parse_channel_ref(channel)
    check_limit(limit)
    raise _todo("find_similar_channels (FR-2)", 9)


@tool_handler("recommend_videos")
def recommend_videos(ctx: AppContext, limit: int = 10) -> ToolResult:
    check_limit(limit)
    raise _todo("recommend_videos (FR-3)", 10)


@tool_handler("analyse_engagement")
def analyse_engagement(
    ctx: AppContext, period_a: Period | None = None, period_b: Period | None = None
) -> ToolResult:
    if (period_a is None) != (period_b is None):
        raise InvalidInputError(
            "Give both period_a and period_b to compare, or neither.",
            details={"parameter": "period_b" if period_b is None else "period_a"},
        )
    for name, period in (("period_a", period_a), ("period_b", period_b)):
        if period is not None and period.start > period.end:
            raise InvalidInputError(f"{name} starts after it ends.", details={"parameter": name})
    raise _todo("analyse_engagement (FR-4)", 11)


@tool_handler("build_playlist_proposal")
def build_playlist_proposal(ctx: AppContext, constraints: PlaylistConstraints) -> ToolResult:
    for vid in [*constraints.candidate_video_ids, *constraints.exclude_videos]:
        extract_video_id(vid)
    for channel in constraints.exclude_channels:
        parse_channel_ref(channel)
    raise _todo("build_playlist_proposal (FR-5)", 12)


@tool_handler("create_playlist")
def create_playlist(ctx: AppContext, proposal_id: str) -> ToolResult:
    if not isinstance(proposal_id, str) or not proposal_id.strip():
        raise InvalidInputError("proposal_id is required.", details={"parameter": "proposal_id"})
    if len(proposal_id) > 100:
        raise InvalidInputError(
            "proposal_id is too long to be a proposal ID.",
            next_step="Pass the proposal_id returned by build_playlist_proposal.",
            details={"parameter": "proposal_id"},
        )
    raise _todo("create_playlist (FR-5)", 12)


@tool_handler("auth_status")
def auth_status(ctx: AppContext) -> ToolResult:
    raise _todo("auth_status (FR-6)", 13)
