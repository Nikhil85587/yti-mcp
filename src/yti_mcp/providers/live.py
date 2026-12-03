"""Provider for the real YouTube Data API v3 (CON-1: official API only).

- Public data uses the API key, sent in the ``X-Goog-Api-Key`` header so it never
  appears in URLs or HTTP logs. Signed-in calls use an OAuth bearer token from
  ``token_provider`` (FR-6 supplies it).
- 10 s timeout per request (SRS §3.4). Only the parts we need are requested, and IDs are
  batched 50 per call.
- ``on_call`` is invoked before every attempt, including retries, because Google
  charges for each request it receives.
- Error mapping (TQ-4): ``quotaExceeded`` is never retried. ``rateLimitExceeded``/429
  and failures to connect are retried up to 3 times with exponential backoff.
  Timeouts, dropped connections and 5xx are retried only for reads: a write
  (``*.insert``) may already have been applied, and repeating it could create a second
  playlist or duplicate items (FR-5.9). The caller decides how to recover from those.
- List calls page at most ``ceil(max_results / 50)`` times, so their cost is bounded and
  matches the quota plan.
"""

from __future__ import annotations

import logging
import sqlite3
import time
from collections.abc import Callable, Sequence
from typing import Any

import httpx

from yti_mcp.errors import (
    AuthRequiredError,
    ChannelRequiredError,
    InvalidInputError,
    NotFoundError,
    QuotaExceededError,
    RateLimitedError,
    ReauthRequiredError,
    UpstreamError,
    YTIError,
)
from yti_mcp.models import Channel, PlaylistItem, PlaylistSummary, Privacy, Subscription, Video
from yti_mcp.providers.base import (
    MAX_IDS_PER_REQUEST,
    CallHook,
    VideoDuration,
    available_video,
    batches,
)
from yti_mcp.providers.metadata_cache import MetadataCache

log = logging.getLogger(__name__)

BASE_URL = "https://www.googleapis.com/youtube/v3"
VIDEO_PARTS = "snippet,contentDetails,statistics,topicDetails,status"
CHANNEL_PARTS = "snippet,contentDetails,statistics,topicDetails,brandingSettings"
VIDEO_FIELDS = (
    "items(id,snippet(title,description,channelId,channelTitle,publishedAt,categoryId,tags,"
    "defaultAudioLanguage,defaultLanguage,liveBroadcastContent),contentDetails(duration),"
    "statistics(viewCount,likeCount,commentCount),topicDetails(topicCategories),"
    "status(privacyStatus,uploadStatus))"
)
CHANNEL_FIELDS = (
    "items(id,snippet(title,description,customUrl,publishedAt),contentDetails(relatedPlaylists(uploads)),"
    "statistics(videoCount,subscriberCount,hiddenSubscriberCount),topicDetails(topicCategories),"
    "brandingSettings(channel(keywords)))"
)

TokenProvider = Callable[[], str]
"""Returns a valid OAuth access token, refreshing it if needed. Raises
``AuthRequiredError`` / ``ReauthRequiredError`` when that is impossible."""

_QUOTA_REASONS = {"quotaExceeded", "dailyLimitExceeded"}
_RATE_REASONS = {"rateLimitExceeded", "userRateLimitExceeded"}
_SCOPE_REASONS = {"insufficientPermissions", "forbidden"}
_KEY_REASONS = {"keyInvalid", "keyExpired", "accessNotConfigured", "ipRefererBlocked"}


class LiveProvider:
    def __init__(
        self,
        *,
        api_key: str | None,
        on_call: CallHook,
        token_provider: TokenProvider | None = None,
        write_token_provider: TokenProvider | None = None,
        timeout: float = 10.0,
        max_retries: int = 3,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
        metadata_cache: MetadataCache | None = None,
    ) -> None:
        self._api_key = api_key
        self._on_call = on_call
        self._token_provider = token_provider
        self._write_token_provider = write_token_provider
        self._timeout = timeout
        self._max_retries = max_retries
        self._sleep = sleep
        self._metadata_cache = metadata_cache if api_key else None
        self._client = httpx.Client(
            base_url=BASE_URL,
            timeout=timeout,
            transport=transport,
            headers={"Accept": "application/json"},
        )

    def close(self) -> None:
        self._client.close()

    # --- Transport ---------------------------------------------------------------

    def _headers(self, auth: str) -> dict[str, str]:
        if auth == "oauth":
            if self._token_provider is None:
                raise AuthRequiredError("This needs you to sign in to YouTube.")
            return {"Authorization": f"Bearer {self._token_provider()}"}
        if self._api_key:
            return {"X-Goog-Api-Key": self._api_key}
        if self._token_provider is not None:
            return {"Authorization": f"Bearer {self._token_provider()}"}
        raise AuthRequiredError(
            "No YouTube API key is configured.",
            next_step="Set the YTI_API_KEY environment variable, or sign in with `yti auth login`.",
        )

    def _request(
        self,
        api_method: str,
        http_method: str,
        path: str,
        *,
        params: dict[str, Any],
        auth: str = "key",
        body: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        params = {k: v for k, v in params.items() if v is not None}
        is_read = http_method == "GET"
        attempt = 0
        while True:
            if not is_read and auth == "oauth" and self._write_token_provider:
                headers = {"Authorization": f"Bearer {self._write_token_provider()}"}
            else:
                headers = self._headers(auth)
            self._on_call(api_method)  # record before sending (FR-7.2)
            retry_after: float | None = None
            cause: Exception | None = None
            try:
                response = self._client.request(
                    http_method, path, params=params, json=body, headers=headers
                )
            except (httpx.ConnectError, httpx.ConnectTimeout) as exc:
                # The request never reached Google, so retrying is safe even for writes.
                error: YTIError = UpstreamError(
                    "Could not connect to YouTube. Check your internet connection.",
                    details={"method": api_method},
                )
                retryable, cause = True, exc
            except httpx.TimeoutException as exc:
                error = UpstreamError(
                    f"YouTube did not respond within {self._timeout:g} seconds.",
                    details={"method": api_method},
                )
                retryable, cause = is_read, exc
            except httpx.TransportError as exc:
                error = UpstreamError(
                    "The connection to YouTube failed.", details={"method": api_method}
                )
                retryable, cause = is_read, exc
            else:
                if response.status_code < 400:
                    return _json_body(response, api_method)
                error, retryable = _map_error(response, api_method)
                if retryable and response.status_code >= 500:
                    retryable = is_read  # a write may have been applied before the 5xx
                retry_after = _retry_after(response)

            if retryable and attempt < self._max_retries:
                delay = retry_after if retry_after is not None else float(2**attempt)
                log.warning("%s failed (%s); retrying in %.1fs", api_method, error.code, delay)
                self._sleep(delay)
                attempt += 1
                continue
            raise error from cause

    def _paged(
        self,
        api_method: str,
        path: str,
        *,
        params: dict[str, Any],
        max_results: int,
        auth: str = "key",
    ) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        page_token: str | None = None
        max_pages = -(-max_results // MAX_IDS_PER_REQUEST)  # ceil; bounds cost (FR-7)
        for _ in range(max_pages):
            data = self._request(
                api_method,
                "GET",
                path,
                params={
                    **params,
                    "maxResults": min(MAX_IDS_PER_REQUEST, max_results - len(items)),
                    "pageToken": page_token,
                },
                auth=auth,
            )
            items.extend(data.get("items", []))
            page_token = data.get("nextPageToken")
            if not page_token or len(items) >= max_results:
                break
        return items[:max_results]

    # --- Public data -------------------------------------------------------------

    def get_videos(self, video_ids: Sequence[str]) -> list[Video]:
        items = self._read_metadata("videos", video_ids, VIDEO_PARTS, VIDEO_FIELDS)
        return [Video.from_api(item) for item in items if available_video(item)]

    def get_channels(self, channel_ids: Sequence[str]) -> list[Channel]:
        items = self._read_metadata("channels", channel_ids, CHANNEL_PARTS, CHANNEL_FIELDS)
        return [Channel.from_api(item) for item in items]

    def _read_metadata(
        self, kind: str, ids: Sequence[str], parts: str, fields: str
    ) -> list[dict[str, Any]]:
        result: list[dict[str, Any]] = []
        for batch in batches(ids):
            found = self._cached_metadata(kind, batch)
            misses = [item_id for item_id in batch if item_id not in found]
            if misses:
                fresh = self._fetch_metadata(kind, misses, parts, fields)
                self._store_metadata(kind, fresh)
                found.update(fresh)
            result.extend(found[item_id] for item_id in batch if item_id in found)
        return result

    def _fetch_metadata(
        self, kind: str, ids: list[str], parts: str, fields: str
    ) -> dict[str, dict[str, Any]]:
        data = self._request(
            f"{kind}.list",
            "GET",
            f"/{kind}",
            params={"part": parts, "fields": fields, "id": ",".join(ids)},
        )
        return {item["id"]: item for item in data.get("items", []) if item["id"] in ids}

    def _cached_metadata(self, kind: str, ids: list[str]) -> dict[str, dict[str, Any]]:
        if self._metadata_cache is not None:
            try:
                return self._metadata_cache.get(kind, ids)
            except (sqlite3.Error, ValueError):
                log.warning("Public metadata cache could not be read")
        return {}

    def _store_metadata(self, kind: str, items: dict[str, dict[str, Any]]) -> None:
        if self._metadata_cache is None:
            return
        if kind == "videos":
            items = {
                item_id: item
                for item_id, item in items.items()
                if available_video(item) and item.get("status", {}).get("privacyStatus") == "public"
            }
        if items:
            try:
                self._metadata_cache.put(kind, items)
            except sqlite3.Error:
                log.warning("Public metadata cache could not be written")

    def resolve_handle(self, handle: str) -> Channel | None:
        data = self._request(
            "channels.list", "GET", "/channels", params={"part": CHANNEL_PARTS, "forHandle": handle}
        )
        items = data.get("items", [])
        return Channel.from_api(items[0]) if items else None

    def search_videos(
        self,
        query: str,
        *,
        max_results: int = 50,
        category_id: str | None = None,
        relevance_language: str | None = None,
        video_duration: VideoDuration | None = None,
        channel_id: str | None = None,
    ) -> list[str]:
        data = self._request(
            "search.list",
            "GET",
            "/search",
            params={
                "part": "id",
                "type": "video",
                "q": query,
                "maxResults": min(max_results, MAX_IDS_PER_REQUEST),
                "videoCategoryId": category_id,
                "relevanceLanguage": relevance_language,
                "videoDuration": video_duration,
                "channelId": channel_id,
            },
        )
        return [i["id"]["videoId"] for i in data.get("items", []) if "videoId" in i.get("id", {})]

    def search_channels(self, query: str, *, max_results: int = 25) -> list[str]:
        data = self._request(
            "search.list",
            "GET",
            "/search",
            params={
                "part": "id",
                "type": "channel",
                "q": query,
                "maxResults": min(max_results, MAX_IDS_PER_REQUEST),
            },
        )
        return [
            i["id"]["channelId"] for i in data.get("items", []) if "channelId" in i.get("id", {})
        ]

    def list_playlist_items(
        self, playlist_id: str, *, max_results: int = 50, signed_in: bool = False
    ) -> list[PlaylistItem]:
        try:
            items = self._paged(
                "playlistItems.list",
                "/playlistItems",
                params={"part": "snippet,contentDetails", "playlistId": playlist_id},
                auth="oauth" if signed_in else "key",
                max_results=max_results,
            )
        except NotFoundError:
            return []  # e.g. a channel with no public uploads (FR-2.5)
        return [PlaylistItem.from_api(i) for i in items]

    def list_video_categories(self, region: str) -> dict[str, str]:
        data = self._request(
            "videoCategories.list",
            "GET",
            "/videoCategories",
            params={"part": "snippet", "regionCode": region},
        )
        return {i["id"]: i.get("snippet", {}).get("title", "") for i in data.get("items", [])}

    # --- Signed-in user ----------------------------------------------------------

    def get_my_channel(self) -> Channel | None:
        data = self._request(
            "channels.list",
            "GET",
            "/channels",
            params={"part": CHANNEL_PARTS, "mine": "true"},
            auth="oauth",
        )
        items = data.get("items", [])
        return Channel.from_api(items[0]) if items else None

    def list_liked_videos(self, *, max_results: int = 200) -> list[Video]:
        items = self._paged(
            "videos.list",
            "/videos",
            params={"part": VIDEO_PARTS, "myRating": "like"},
            max_results=max_results,
            auth="oauth",
        )
        return [Video.from_api(i) for i in items]

    def list_subscriptions(self, *, max_results: int = 200) -> list[Subscription]:
        items = self._paged(
            "subscriptions.list",
            "/subscriptions",
            params={"part": "snippet", "mine": "true"},
            max_results=max_results,
            auth="oauth",
        )
        return [Subscription.from_api(i) for i in items]

    def list_my_playlists(self, *, max_results: int = 50) -> list[PlaylistSummary]:
        items = self._paged(
            "playlists.list",
            "/playlists",
            params={"part": "snippet,contentDetails,status", "mine": "true"},
            max_results=max_results,
            auth="oauth",
        )
        return [PlaylistSummary.from_api(i) for i in items]

    def insert_playlist(self, title: str, description: str, privacy: Privacy) -> str:
        data = self._request(
            "playlists.insert",
            "POST",
            "/playlists",
            params={"part": "snippet,status"},
            auth="oauth",
            body={
                "snippet": {"title": title, "description": description},
                "status": {"privacyStatus": privacy},
            },
        )
        playlist_id = data.get("id")
        if not isinstance(playlist_id, str) or not playlist_id:
            raise UpstreamError(
                "YouTube did not return the new playlist's ID.",
                next_step="Check your YouTube playlists before trying again, to avoid a duplicate.",
                details={"method": "playlists.insert"},
            )
        return playlist_id

    def insert_playlist_item(self, playlist_id: str, video_id: str, position: int) -> None:
        self._request(
            "playlistItems.insert",
            "POST",
            "/playlistItems",
            params={"part": "snippet"},
            auth="oauth",
            body={
                "snippet": {
                    "playlistId": playlist_id,
                    "position": position,
                    "resourceId": {"kind": "youtube#video", "videoId": video_id},
                }
            },
        )


def _json_body(response: httpx.Response, api_method: str) -> dict[str, Any]:
    """Parse a success body. Anything but a JSON object is an upstream error."""
    if not response.content:
        return {}
    try:
        data = response.json()
    except ValueError:
        data = None
    if not isinstance(data, dict):
        raise UpstreamError(
            "YouTube returned a response that could not be read.",
            details={"method": api_method, "http_status": response.status_code},
        )
    return data


def _reason(response: httpx.Response) -> str:
    try:
        body = response.json()
    except ValueError:
        return ""
    error = body.get("error") if isinstance(body, dict) else None
    if not isinstance(error, dict):
        return ""
    errors = error.get("errors")
    if isinstance(errors, list) and errors and isinstance(errors[0], dict):
        if errors[0].get("reason"):
            return str(errors[0]["reason"])
    return str(error.get("status", ""))


def _retry_after(response: httpx.Response) -> float | None:
    """Seconds from a numeric Retry-After header, clamped to 0-30. HTTP-date values are
    ignored (exponential backoff is used instead)."""
    raw = response.headers.get("Retry-After")
    if raw is None:
        return None
    try:
        return min(max(float(raw), 0.0), 30.0)
    except ValueError:
        return None


def _map_error(response: httpx.Response, api_method: str) -> tuple[YTIError, bool]:
    """Translate an API error response into (error, retryable)."""
    status, reason = response.status_code, _reason(response)
    details = {"method": api_method, "http_status": status, "reason": reason}

    if reason in _QUOTA_REASONS:
        return QuotaExceededError("YouTube's daily quota is exhausted.", details=details), False
    if status == 429 or reason in _RATE_REASONS:
        return RateLimitedError("YouTube is rate-limiting requests.", details=details), True
    if reason == "youtubeSignupRequired":
        return ChannelRequiredError(
            "This Google account has no YouTube channel.", details=details
        ), False
    if reason in _KEY_REASONS:
        return (
            UpstreamError(
                "YouTube rejected the API key.",
                next_step="Check YTI_API_KEY and that the YouTube Data API v3 is enabled.",
                details=details,
            ),
            False,
        )
    if status == 401:
        return ReauthRequiredError("YouTube did not accept the sign-in.", details=details), False
    if status == 403 and reason in _SCOPE_REASONS:
        return (
            AuthRequiredError(
                "This needs extra YouTube permission.",
                next_step="Run `yti auth login` and grant the requested access, then retry.",
                details=details,
            ),
            False,
        )
    if status == 404:
        return NotFoundError("YouTube could not find that resource.", details=details), False
    if status == 400:
        return InvalidInputError("YouTube rejected the request as invalid.", details=details), False
    if status >= 500:
        return UpstreamError("YouTube had a temporary server error.", details=details), True
    return UpstreamError("YouTube returned an unexpected error.", details=details), False
