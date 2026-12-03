"""Read-only MCP resources specified in SRS §3.3."""

from dataclasses import asdict

from mcp.server.mcpserver import MCPServer

from yti_mcp.app import AppContext
from yti_mcp.errors import ChannelNotFoundError, InvalidInputError
from yti_mcp.models import ToolResult
from yti_mcp.parsing.ids import CHANNEL_ID_RE, VIDEO_ID_RE
from yti_mcp.tools.common import UNTRUSTED_NOTE, Envelope, error_envelope, tool_handler
from yti_mcp.tools.quota_status import get_quota_status
from yti_mcp.tools.video import get_video_details


@tool_handler("channel_resource")
def _channel(ctx: AppContext, channel_id: str) -> ToolResult:
    if not CHANNEL_ID_RE.fullmatch(channel_id):
        raise InvalidInputError("Pass a 24-character channel ID starting with UC.")
    ctx.quota.preflight(["channels.list"], tool="channel_resource")
    channels = ctx.provider.get_channels([channel_id])
    if not channels:
        raise ChannelNotFoundError("No channel matched the supplied ID.")
    return ToolResult(
        data={"channel": channels[0].to_dict(), "untrusted_note": UNTRUSTED_NOTE},
        summary="Public channel metadata.",
    )


@tool_handler("likes_resource")
def _likes(ctx: AppContext) -> ToolResult:
    ctx.quota.preflight(["videos.list"] * 4, tool="likes_resource")
    items = ctx.provider.list_liked_videos(max_results=200)
    return ToolResult(
        {"likes": [v.to_dict() for v in items], "untrusted_note": UNTRUSTED_NOTE},
        f"Returned {len(items)} liked videos.",
    )


@tool_handler("subscriptions_resource")
def _subscriptions(ctx: AppContext) -> ToolResult:
    ctx.quota.preflight(["subscriptions.list"] * 4, tool="subscriptions_resource")
    items = ctx.provider.list_subscriptions(max_results=200)
    return ToolResult(
        {"subscriptions": [asdict(s) for s in items], "untrusted_note": UNTRUSTED_NOTE},
        f"Returned {len(items)} subscriptions.",
    )


@tool_handler("playlists_resource")
def _playlists(ctx: AppContext) -> ToolResult:
    ctx.quota.preflight(["playlists.list"], tool="playlists_resource")
    items = ctx.provider.list_my_playlists(max_results=50)
    return ToolResult(
        {"playlists": [asdict(p) for p in items], "untrusted_note": UNTRUSTED_NOTE},
        f"Returned {len(items)} playlists.",
    )


def register_resources(server: MCPServer, ctx: AppContext) -> None:
    @server.resource("youtube://video/{id}", mime_type="application/json")
    def video(id: str) -> Envelope:
        """Public video metadata and metadata-only summary guidance."""
        if not VIDEO_ID_RE.fullmatch(id):
            return error_envelope(InvalidInputError("Pass an 11-character video ID."))
        return get_video_details(ctx, id)

    @server.resource("youtube://channel/{id}", mime_type="application/json")
    def channel(id: str) -> Envelope:
        """Public channel metadata by canonical channel ID."""
        return _channel(ctx, id)

    @server.resource("youtube://me/likes", mime_type="application/json")
    def likes() -> Envelope:
        """Up to 200 videos liked by the signed-in user."""
        return _likes(ctx)

    @server.resource("youtube://me/subscriptions", mime_type="application/json")
    def subscriptions() -> Envelope:
        """Up to 200 subscriptions for the signed-in user."""
        return _subscriptions(ctx)

    @server.resource("youtube://me/playlists", mime_type="application/json")
    def playlists() -> Envelope:
        """Up to 50 playlists owned by the signed-in user."""
        return _playlists(ctx)

    @server.resource("quota://today", mime_type="application/json")
    def quota_today() -> Envelope:
        """Today's local quota usage, remaining units and playlist reserve."""
        return get_quota_status(ctx)
