"""Feature tool handlers with frozen MCP interfaces.

Each stub validates its input exactly as the finished tool will (so the contract is
testable now), then returns ``not_implemented`` naming the tracking issue. Feature
owners replace the body; the signature and validation stay.
"""

from __future__ import annotations

from yti_mcp.app import AppContext
from yti_mcp.channel_similarity import discover_channels, public_profile, rank_channels
from yti_mcp.errors import (
    ChannelNotFoundError,
    ChannelUnavailableError,
    InvalidInputError,
    NotImplementedYetError,
    VideoUnavailableError,
)
from yti_mcp.models import Period, PlaylistConstraints, ToolResult
from yti_mcp.parsing import extract_video_id, parse_channel_ref
from yti_mcp.quota import plan_for_tool
from yti_mcp.similarity import is_short, rank_videos, search_terms
from yti_mcp.tools.common import UNTRUSTED_NOTE, check_limit, tool_handler


def _todo(feature: str, issue: int) -> NotImplementedYetError:
    return NotImplementedYetError(
        f"{feature} is not implemented yet.",
        details={"issue": f"#{issue}"},
    )


@tool_handler("find_similar_videos")
def find_similar_videos(
    ctx: AppContext, video: str, limit: int = 10, include_shorts: bool = False
) -> ToolResult:
    seed_id = extract_video_id(video)
    check_limit(limit)
    if not isinstance(include_shorts, bool):
        raise InvalidInputError("include_shorts must be a boolean.")
    name = "find_similar_videos"
    ctx.quota.preflight(plan_for_tool(name), tool=name)
    seeds = ctx.provider.get_videos([seed_id])
    if not seeds:
        raise VideoUnavailableError(f"Video {seed_id} is unavailable.")
    seed = seeds[0]
    query = search_terms(seed.title, " ".join(seed.tags), seed.description)
    warnings = (
        [] if seed.tags else ["Seed has no tags; text similarity uses its title and description."]
    )
    ids = ctx.provider.search_videos(query, category_id=seed.category_id) if query else []
    allow_shorts = include_shorts or is_short(seed)
    candidates = {
        v.id: v
        for v in ctx.provider.get_videos(ids)
        if v.id != seed_id
        and v.privacy_status != "private"
        and (v.view_count is None or v.view_count >= 100)
        and (allow_shorts or not is_short(v))
    }
    rows = []
    for match in rank_videos(seed, list(candidates.values()), ctx.settings.video_weights)[:limit]:
        v = candidates[match.id]
        rows.append(
            {
                "id": v.id,
                "url": v.url,
                "title": v.title,
                "channel_id": v.channel_id,
                "channel_title": v.channel_title,
                "duration_seconds": v.duration_seconds,
                "score": match.score,
                "top_features": match.explanation(),
            }
        )
    return ToolResult(
        data={"videos": rows, "untrusted_note": UNTRUSTED_NOTE},
        summary=f"Found {len(rows)} similar videos.",
        warnings=warnings,
    )


@tool_handler("find_similar_channels")
def find_similar_channels(ctx: AppContext, channel: str, limit: int = 10) -> ToolResult:
    ref = parse_channel_ref(channel)
    check_limit(limit)
    name = "find_similar_channels"
    ctx.quota.preflight(plan_for_tool(name), tool=name)
    if ref.kind == "handle":
        source = ctx.provider.resolve_handle(ref.value)
    else:
        source = next(iter(ctx.provider.get_channels([ref.value])), None)
    if source is None:
        raise ChannelNotFoundError(f"No channel matches {ref.value}.")
    seed = public_profile(ctx.provider, source)
    if seed is None:
        raise ChannelUnavailableError("No recent public uploads are available for this channel.")
    ids = discover_channels(ctx.provider, seed)
    channels = ctx.provider.get_channels(ids)
    profiles = [
        profile
        for candidate in channels
        if (profile := public_profile(ctx.provider, candidate)) is not None
    ]
    by_id = {profile.channel.id: profile.channel for profile in profiles}
    rows = []
    for match in rank_channels(seed, profiles)[:limit]:
        candidate = by_id[match.id]
        rows.append(
            {
                "id": candidate.id,
                "title": candidate.title,
                "url": candidate.url,
                "score": match.score,
                "top_features": match.explanation(),
            }
        )
    return ToolResult(
        data={"channels": rows, "untrusted_note": UNTRUSTED_NOTE},
        summary=f"Found {len(rows)} similar channels.",
    )


@tool_handler("recommend_videos")
def recommend_videos(ctx: AppContext, limit: int = 10) -> ToolResult:
    check_limit(limit)
    from yti_mcp.recommendations import recommend

    return recommend(ctx, limit)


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
    from yti_mcp.engagement import analyse

    return analyse(ctx, period_a, period_b)


@tool_handler("build_playlist_proposal")
def build_playlist_proposal(ctx: AppContext, constraints: PlaylistConstraints) -> ToolResult:
    for vid in [*constraints.candidate_video_ids, *constraints.exclude_videos]:
        extract_video_id(vid)
    for channel in constraints.exclude_channels:
        parse_channel_ref(channel)
    from yti_mcp.playlist_write import propose

    return propose(ctx, constraints)


@tool_handler("create_playlist")
def create_playlist(ctx: AppContext, proposal_id: str, confirmation: str = "") -> ToolResult:
    if not isinstance(proposal_id, str) or not proposal_id.strip():
        raise InvalidInputError("proposal_id is required.", details={"parameter": "proposal_id"})
    if len(proposal_id) > 100:
        raise InvalidInputError(
            "proposal_id is too long to be a proposal ID.",
            next_step="Pass the proposal_id returned by build_playlist_proposal.",
            details={"parameter": "proposal_id"},
        )
    from yti_mcp.playlist_write import create

    return create(ctx, proposal_id, confirmation)


@tool_handler("auth_status")
def auth_status(ctx: AppContext) -> ToolResult:
    from yti_mcp.oauth import READ, OAuth

    if ctx.settings.provider == "live":
        session = OAuth(ctx.settings.data_dir).load()
        scopes = list(session["granted"]) if session else []
    else:
        scopes = [READ] if getattr(ctx.provider, "signed_in", False) else []
    has_channel = False
    if scopes:
        ctx.quota.preflight(plan_for_tool("auth_status"), tool="auth_status")
        has_channel = ctx.provider.get_my_channel() is not None
    return ToolResult(
        {"signed_in": bool(scopes), "scopes": scopes, "has_channel": has_channel},
        "Signed in." if scopes else "Signed out.",
    )
