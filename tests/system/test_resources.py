"""SRS §3.3 resource discovery, content, access and preflight over MCP."""

import json

import pytest
from mcp import Client

from tests.conftest import CHANNEL_A, MakeContext, provider_calls
from yti_mcp.app import AppContext
from yti_mcp.server import create_server


async def read(ctx: AppContext, uri: str) -> dict:
    async with Client(create_server(ctx)) as client:
        content = (await client.read_resource(uri)).contents[0]
    assert content.mime_type == "application/json"
    return json.loads(content.text)


async def test_discovery_is_offline(ctx: AppContext) -> None:
    async with Client(create_server(ctx)) as client:
        static = (await client.list_resources()).resources
        templates = (await client.list_resource_templates()).resource_templates
    assert {str(r.uri) for r in static} == {
        "youtube://me/likes",
        "youtube://me/subscriptions",
        "youtube://me/playlists",
        "quota://today",
    }
    assert {r.uri_template for r in templates} == {"youtube://video/{id}", "youtube://channel/{id}"}
    assert provider_calls(ctx) == []


@pytest.mark.parametrize(
    ("uri", "field"),
    [
        ("youtube://video/fixtureVid1", "video"),
        (f"youtube://channel/{CHANNEL_A}", "channel"),
        ("youtube://me/likes", "likes"),
        ("youtube://me/subscriptions", "subscriptions"),
        ("youtube://me/playlists", "playlists"),
        ("quota://today", "quota"),
    ],
)
async def test_read_resource(ctx: AppContext, uri: str, field: str) -> None:
    payload = await read(ctx, uri)
    assert payload["ok"] and payload["data"][field]
    if field == "quota":
        assert provider_calls(ctx) == []


@pytest.mark.parametrize("field", ["likes", "subscriptions", "playlists"])
async def test_account_requires_sign_in(make_context: MakeContext, field: str) -> None:
    ctx = make_context(signed_in=False)
    error = (await read(ctx, f"youtube://me/{field}"))["error"]
    assert error["code"] == "auth_required" and error["next_step"]
    assert provider_calls(ctx) == []


@pytest.mark.parametrize("uri", ["youtube://video/bad", "youtube://channel/bad"])
async def test_invalid_id_costs_nothing(ctx: AppContext, uri: str) -> None:
    error = (await read(ctx, uri))["error"]
    assert error["code"] == "invalid_input" and error["next_step"]
    assert provider_calls(ctx) == []


async def test_private_resource_preserves_reserve(make_context: MakeContext) -> None:
    ctx = make_context(daily_share=1003, playlist_reserve=1000)
    error = (await read(ctx, "youtube://me/likes"))["error"]
    assert error["next_step"] and error["details"]["needed"] == 4
    assert provider_calls(ctx) == []
