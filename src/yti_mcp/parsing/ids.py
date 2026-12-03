"""Extract YouTube IDs from URLs or bare IDs (FR-1.1, FR-2.1).

Validation happens before any API call, so malformed input costs no quota (TQ-4).
All patterns are applied with ``fullmatch``: ``re.match`` with ``$`` would also accept a
trailing newline (for example from ``%0A`` in a URL) and pass it on to the API.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal
from urllib.parse import ParseResult, parse_qs, unquote, urlparse

from yti_mcp.errors import InvalidInputError

VIDEO_ID_RE = re.compile(r"[A-Za-z0-9_-]{11}")
CHANNEL_ID_RE = re.compile(r"UC[A-Za-z0-9_-]{22}")
# Handles are 3-30 characters and may use non-Latin scripts, so allow anything except
# whitespace, control characters and characters that are structural in URLs.
HANDLE_RE = re.compile(r"@[^\s\x00-\x1f\x7f/\\?#&@=%\"'<>]{3,30}")

_YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"}
_NOCOOKIE_HOSTS = {"youtube-nocookie.com", "www.youtube-nocookie.com"}
_SHORT_HOSTS = {"youtu.be", "www.youtu.be"}
_MAX_INPUT_LEN = 2048


@dataclass(frozen=True)
class ChannelRef:
    """A channel reference: either a ``UC...`` ID or an ``@handle``."""

    kind: Literal["id", "handle"]
    value: str


def extract_video_id(value: str) -> str:
    """Return the 11-character video ID from a watch, youtu.be, Shorts, embed or live URL,
    or from a bare ID. Raises ``InvalidInputError`` for anything else."""
    text = _clean(value, "video")
    if VIDEO_ID_RE.fullmatch(text):
        return text

    url = _parse_url(text, "video")
    host = (url.hostname or "").lower()
    parts = [p for p in url.path.split("/") if p]
    candidate: str | None = None

    if host in _SHORT_HOSTS:
        candidate = parts[0] if parts else None
    elif host in _YOUTUBE_HOSTS:
        if parts[:1] == ["watch"]:
            candidate = parse_qs(url.query).get("v", [None])[0]
        elif len(parts) >= 2 and parts[0] in {"shorts", "embed", "live", "v"}:
            candidate = parts[1]
    elif host in _NOCOOKIE_HOSTS and len(parts) >= 2 and parts[0] == "embed":
        candidate = parts[1]

    if candidate and VIDEO_ID_RE.fullmatch(candidate):
        return candidate
    raise InvalidInputError(
        f"Not a valid YouTube video URL or ID: {_preview(value)}",
        next_step="Pass a youtube.com/watch?v=… or youtu.be/… link, a /shorts/ link, "
        "or an 11-character video ID.",
        details={"parameter": "video"},
    )


def parse_channel_ref(value: str) -> ChannelRef:
    """Classify a channel reference from a ``UC…`` ID, an ``@handle``, or a
    youtube.com/channel/… or youtube.com/@… URL."""
    text = _clean(value, "channel")
    if CHANNEL_ID_RE.fullmatch(text):
        return ChannelRef("id", text)
    if HANDLE_RE.fullmatch(text):
        return ChannelRef("handle", text)

    url = _parse_url(text, "channel")
    if (url.hostname or "").lower() in _YOUTUBE_HOSTS:
        parts = [unquote(p) for p in url.path.split("/") if p]
        if len(parts) >= 2 and parts[0] == "channel" and CHANNEL_ID_RE.fullmatch(parts[1]):
            return ChannelRef("id", parts[1])
        if parts and HANDLE_RE.fullmatch(parts[0]):
            return ChannelRef("handle", parts[0])

    raise InvalidInputError(
        f"Not a valid YouTube channel URL, @handle or ID: {_preview(value)}",
        next_step="Pass a youtube.com/@handle link, an @handle, or a channel ID starting with UC.",
        details={"parameter": "channel"},
    )


def _parse_url(text: str, parameter: str) -> ParseResult:
    try:
        return urlparse(text if "://" in text else f"https://{text}")
    except ValueError as exc:
        raise InvalidInputError(
            f"The {parameter} URL is malformed.",
            next_step=f"Pass a valid YouTube {parameter} URL or ID.",
            details={"parameter": parameter},
        ) from exc


def _clean(value: object, parameter: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise InvalidInputError(
            f"The {parameter} parameter is empty.",
            next_step="Pass a YouTube URL or ID.",
            details={"parameter": parameter},
        )
    if len(value) > _MAX_INPUT_LEN:
        raise InvalidInputError(
            f"The {parameter} parameter is too long.",
            next_step="Pass a single URL or ID.",
            details={"parameter": parameter},
        )
    return value.strip()


def _preview(value: str) -> str:
    """Short, quoted echo of user input for error messages (never the whole input)."""
    return repr(value[:80])
