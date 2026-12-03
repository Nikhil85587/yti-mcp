"""TQ-2 / TQ-4: LiveProvider against a mocked HTTP transport (never the real API, TQ-5).

Covers request shape (parts, batching, key in a header), paging, and the mapping of
YouTube errors: quotaExceeded, rate limiting with backoff, youtubeSignupRequired,
expired sign-in, timeouts.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
import pytest

from yti_mcp.errors import (
    AuthRequiredError,
    ChannelRequiredError,
    QuotaExceededError,
    RateLimitedError,
    ReauthRequiredError,
    UpstreamError,
)
from yti_mcp.providers import LiveProvider
from yti_mcp.providers.metadata_cache import CACHE_TTL_SECONDS, MetadataCache

Handler = Callable[[httpx.Request], httpx.Response]


def api_error(status: int, reason: str) -> httpx.Response:
    return httpx.Response(
        status, json={"error": {"code": status, "errors": [{"reason": reason}], "message": "x"}}
    )


def video_item(vid: str) -> dict[str, Any]:
    return {"id": vid, "snippet": {"title": f"T {vid}"}, "contentDetails": {"duration": "PT1M"}}


class Harness:
    def __init__(
        self,
        handler: Handler,
        *,
        api_key: str | None = "test-key",
        token: str | None = None,
        cache: MetadataCache | None = None,
    ) -> None:
        self.requests: list[httpx.Request] = []
        self.charged: list[str] = []
        self.sleeps: list[float] = []

        def recording(request: httpx.Request) -> httpx.Response:
            self.requests.append(request)
            return handler(request)

        self.provider = LiveProvider(
            api_key=api_key,
            on_call=self.charged.append,
            token_provider=(lambda: token) if token else None,
            transport=httpx.MockTransport(recording),
            sleep=self.sleeps.append,
            metadata_cache=cache,
        )


def test_videos_request_shape_and_key_header() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        ids = request.url.params["id"].split(",")
        return httpx.Response(200, json={"items": [video_item(i) for i in reversed(ids)]})

    h = Harness(handler)
    videos = h.provider.get_videos(["aaaaaaaaaaa", "bbbbbbbbbbb"])

    assert [v.id for v in videos] == ["aaaaaaaaaaa", "bbbbbbbbbbb"]  # request order kept
    request = h.requests[0]
    assert request.url.path == "/youtube/v3/videos"
    assert request.url.params["part"] == "snippet,contentDetails,statistics,topicDetails,status"
    assert "status(privacyStatus,uploadStatus)" in request.url.params["fields"]
    assert request.headers["X-Goog-Api-Key"] == "test-key"
    assert "test-key" not in str(request.url)  # never in URLs or logs
    assert h.charged == ["videos.list"]


def test_public_metadata_cache_persists_order_and_expires(tmp_path: Path) -> None:
    now = 100_000.0

    def clock() -> float:
        return now

    def handler(request: httpx.Request) -> httpx.Response:
        ids = request.url.params["id"].split(",")
        return httpx.Response(
            200,
            json={
                "items": [
                    {**video_item(item_id), "status": {"privacyStatus": "public"}}
                    for item_id in reversed(ids)
                ]
            },
        )

    path = tmp_path / "yti.sqlite3"
    first = Harness(handler, cache=MetadataCache(path, clock=clock))
    first.provider.get_videos(["a"])
    second = Harness(handler, cache=MetadataCache(path, clock=clock))
    assert [video.id for video in second.provider.get_videos(["b", "a", "b"])] == ["b", "a"]
    assert [request.url.params["id"] for request in second.requests] == ["b"]
    assert second.charged == ["videos.list"]

    now += CACHE_TTL_SECONDS
    second.provider.get_videos(["a", "b"])
    assert [request.url.params["id"] for request in second.requests] == ["b", "a,b"]
    assert second.charged == ["videos.list", "videos.list"]


def test_nonpublic_missing_and_oauth_data_do_not_enter_cache(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        ids = request.url.params["id"].split(",")
        items = {
            "public": {**video_item("public"), "status": {"privacyStatus": "public"}},
            "unlisted": {**video_item("unlisted"), "status": {"privacyStatus": "unlisted"}},
            "private": {**video_item("private"), "status": {"privacyStatus": "private"}},
        }
        return httpx.Response(200, json={"items": [items[i] for i in ids if i in items]})

    cache = MetadataCache(tmp_path / "yti.sqlite3")
    oauth = Harness(handler, api_key=None, token="fixture-token", cache=cache)
    oauth.provider.get_videos(["public"])
    assert cache.get("videos", ["public"]) == {}

    public = Harness(handler, cache=cache)
    ids = ["public", "unlisted", "private", "missing"]
    assert [video.id for video in public.provider.get_videos(ids)] == ["public", "unlisted"]
    public.provider.get_videos(ids)
    assert [request.url.params["id"] for request in public.requests] == [
        "public,unlisted,private,missing",
        "unlisted,private,missing",
    ]


def test_channel_cache_is_separate_from_video_cache(tmp_path: Path) -> None:
    h = Harness(
        lambda _: httpx.Response(
            200, json={"items": [{"id": "channel", "snippet": {"title": "C"}}]}
        ),
        cache=MetadataCache(tmp_path / "yti.sqlite3"),
    )
    assert [channel.title for channel in h.provider.get_channels(["channel"])] == ["C"]
    assert [channel.title for channel in h.provider.get_channels(["channel"])] == ["C"]
    assert h.charged == ["channels.list"]
    h.provider.get_videos(["channel"])
    assert h.charged == ["channels.list", "videos.list"]


def test_unavailable_video_metadata_is_excluded_before_ranking() -> None:
    statuses = [
        {"privacyStatus": "private"},
        {"uploadStatus": "failed"},
        {"uploadStatus": "rejected"},
        {"uploadStatus": "deleted"},
        {"privacyStatus": "public", "uploadStatus": "processed"},
    ]
    items = [{**video_item(str(i)), "status": status} for i, status in enumerate(statuses)]
    h = Harness(lambda _: httpx.Response(200, json={"items": items}))
    assert [v.id for v in h.provider.get_videos([item["id"] for item in items])] == ["4"]


def test_ids_batched_by_fifty() -> None:
    h = Harness(lambda r: httpx.Response(200, json={"items": []}))
    h.provider.get_videos([f"v{i:010d}" for i in range(101)])
    assert [len(r.url.params["id"].split(",")) for r in h.requests] == [50, 50, 1]
    assert h.charged == ["videos.list"] * 3


def test_paging_follows_next_page_token() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.params.get("pageToken") == "p2":
            return httpx.Response(200, json={"items": [{"contentDetails": {"videoId": "b" * 11}}]})
        return httpx.Response(
            200,
            json={"items": [{"contentDetails": {"videoId": "a" * 11}}], "nextPageToken": "p2"},
        )

    h = Harness(handler)
    items = h.provider.list_playlist_items("UU" + "x" * 22, max_results=100)
    assert [i.video_id for i in items] == ["a" * 11, "b" * 11]
    assert h.charged == ["playlistItems.list"] * 2


def test_missing_uploads_playlist_returns_empty() -> None:
    h = Harness(lambda r: api_error(404, "playlistNotFound"))
    assert h.provider.list_playlist_items("UU" + "x" * 22) == []


def test_quota_exceeded_is_never_retried() -> None:
    h = Harness(lambda r: api_error(403, "quotaExceeded"))
    with pytest.raises(QuotaExceededError):
        h.provider.search_videos("dp")
    assert len(h.requests) == 1
    assert h.sleeps == []


def test_rate_limit_retries_with_backoff_then_fails() -> None:
    h = Harness(lambda r: api_error(403, "rateLimitExceeded"))
    with pytest.raises(RateLimitedError):
        h.provider.get_videos(["aaaaaaaaaaa"])
    assert len(h.requests) == 4  # first try + 3 retries
    assert h.sleeps == [1.0, 2.0, 4.0]
    assert h.charged == ["videos.list"] * 4  # every attempt is charged


def test_rate_limit_recovers_and_honours_retry_after() -> None:
    responses = iter(
        [
            httpx.Response(429, headers={"Retry-After": "3"}),
            httpx.Response(200, json={"items": [video_item("aaaaaaaaaaa")]}),
        ]
    )
    h = Harness(lambda r: next(responses))
    assert len(h.provider.get_videos(["aaaaaaaaaaa"])) == 1
    assert h.sleeps == [3.0]


def test_server_errors_are_retried() -> None:
    responses = iter([httpx.Response(503), httpx.Response(200, json={"items": []})])
    h = Harness(lambda r: next(responses))
    assert h.provider.get_videos(["aaaaaaaaaaa"]) == []
    assert len(h.requests) == 2


def test_timeout_is_retried_then_reported() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=request)

    h = Harness(handler)
    with pytest.raises(UpstreamError) as err:
        h.provider.get_videos(["aaaaaaaaaaa"])
    assert "10 seconds" in err.value.message
    assert len(h.requests) == 4


def test_youtube_signup_required() -> None:
    h = Harness(lambda r: api_error(401, "youtubeSignupRequired"), token="tok")
    with pytest.raises(ChannelRequiredError):
        h.provider.insert_playlist("DP", "", "private")


def test_rejected_token_needs_reauthorisation() -> None:
    h = Harness(lambda r: api_error(401, "authError"), token="tok")
    with pytest.raises(ReauthRequiredError):
        h.provider.list_subscriptions()


def test_missing_scope_asks_for_permission() -> None:
    h = Harness(lambda r: api_error(403, "insufficientPermissions"), token="tok")
    with pytest.raises(AuthRequiredError):
        h.provider.insert_playlist("DP", "", "private")


def test_signed_in_call_without_session_makes_no_request() -> None:
    h = Harness(lambda r: httpx.Response(200, json={}))
    with pytest.raises(AuthRequiredError):
        h.provider.list_liked_videos()
    assert h.requests == [] and h.charged == []


def test_no_api_key_and_no_session() -> None:
    h = Harness(lambda r: httpx.Response(200, json={}), api_key=None)
    with pytest.raises(AuthRequiredError) as err:
        h.provider.get_videos(["aaaaaaaaaaa"])
    assert "YTI_API_KEY" in err.value.next_step
    assert h.requests == []


def test_bad_api_key_is_explained() -> None:
    h = Harness(lambda r: api_error(400, "keyInvalid"))
    with pytest.raises(UpstreamError) as err:
        h.provider.get_videos(["aaaaaaaaaaa"])
    assert "API key" in err.value.message


def test_insert_playlist_item_body() -> None:
    h = Harness(lambda r: httpx.Response(200, json={"id": "PLnew"}), token="tok")
    h.provider.insert_playlist_item("PLnew", "aaaaaaaaaaa", 2)
    request = h.requests[0]
    assert request.method == "POST"
    assert request.headers["Authorization"] == "Bearer tok"
    assert b'"videoId":"aaaaaaaaaaa"' in request.content.replace(b" ", b"")
    assert h.charged == ["playlistItems.insert"]


# --- Regressions found in review (TQ-8) ----------------------------------------------


def test_write_is_not_retried_after_server_error() -> None:
    """A 5xx after a write may mean it was applied; retrying could create a second
    playlist (FR-5.9). Reads are still retried (test_server_errors_are_retried)."""
    h = Harness(lambda r: httpx.Response(503), token="tok")
    with pytest.raises(UpstreamError):
        h.provider.insert_playlist("DP", "", "private")
    assert len(h.requests) == 1


def test_write_is_not_retried_after_read_timeout() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=request)

    h = Harness(handler, token="tok")
    with pytest.raises(UpstreamError):
        h.provider.insert_playlist_item("PLx", "aaaaaaaaaaa", 0)
    assert len(h.requests) == 1


def test_write_is_retried_when_connection_never_opened() -> None:
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            raise httpx.ConnectError("refused", request=request)
        return httpx.Response(200, json={"id": "PLnew"})

    h = Harness(handler, token="tok")
    assert h.provider.insert_playlist("DP", "", "private") == "PLnew"
    assert len(h.requests) == 2


def test_write_is_retried_when_rate_limited() -> None:
    responses = iter([api_error(403, "rateLimitExceeded"), httpx.Response(200, json={"id": "PLx"})])
    h = Harness(lambda r: next(responses), token="tok")
    assert h.provider.insert_playlist("DP", "", "private") == "PLx"
    assert len(h.requests) == 2


def test_negative_retry_after_does_not_crash() -> None:
    responses = iter(
        [
            httpx.Response(429, headers={"Retry-After": "-5"}),
            httpx.Response(200, json={"items": []}),
        ]
    )
    h = Harness(lambda r: next(responses))
    h.provider.get_videos(["aaaaaaaaaaa"])
    assert h.sleeps == [0.0]


def test_non_json_success_body_is_an_upstream_error() -> None:
    h = Harness(lambda r: httpx.Response(200, text="<html>proxy page</html>"))
    with pytest.raises(UpstreamError):
        h.provider.get_videos(["aaaaaaaaaaa"])


def test_non_object_error_body_is_still_mapped() -> None:
    h = Harness(lambda r: httpx.Response(404, json=["unexpected"]))
    assert h.provider.list_playlist_items("UU" + "x" * 22) == []


def test_paging_is_capped_even_if_api_keeps_returning_tokens() -> None:
    """Regression: paging looped while pages came back short, so cost was unbounded."""
    h = Harness(
        lambda r: httpx.Response(200, json={"items": [], "nextPageToken": "again"}), token="tok"
    )
    assert h.provider.list_subscriptions(max_results=120) == []
    assert h.charged == ["subscriptions.list"] * 3  # ceil(120 / 50)


def test_timeout_message_uses_configured_timeout() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=request)

    provider = LiveProvider(
        api_key="k",
        on_call=lambda m: None,
        timeout=2.5,
        max_retries=0,
        transport=httpx.MockTransport(handler),
    )
    with pytest.raises(UpstreamError) as err:
        provider.get_videos(["aaaaaaaaaaa"])
    assert "2.5 seconds" in err.value.message


def test_playlist_insert_without_id_is_reported() -> None:
    h = Harness(lambda r: httpx.Response(200, json={}), token="tok")
    with pytest.raises(UpstreamError) as err:
        h.provider.insert_playlist("DP", "", "private")
    assert "duplicate" in err.value.next_step
