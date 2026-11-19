"""Extract YouTube IDs from URLs or bare IDs (FR-1.1, FR-2.1).

Validation happens before any API call, so malformed input costs no quota (TQ-4).
"""

from __future__ import annotations

import re
from urllib.parse import parse_qs, urlparse

from yti_mcp.errors import InvalidInputError

VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
CHANNEL_ID_RE = re.compile(r"^UC[A-Za-z0-9_-]{22}$")
HANDLE_RE = re.compile(r"^@[A-Za-z0-9._-]{3,30}$")

_YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"}
_MAX_INPUT_LEN = 2048


def extract_video_id(value: str) -> str:
    """Return the 11-character video ID from a watch/short/Shorts/embed URL or a bare ID."""
    text = _clean(value)
    if VIDEO_ID_RE.match(text):
        return text

    url = urlparse(text if "://" in text else f"https://{text}")
    host = (url.hostname or "").lower()
    candidate: str | None = None

    if host in {"youtu.be", "www.youtu.be"}:
        candidate = url.path.lstrip("/").split("/")[0]
    elif host in _YOUTUBE_HOSTS:
        parts = [p for p in url.path.split("/") if p]
        if parts[:1] == ["watch"]:
            candidate = parse_qs(url.query).get("v", [None])[0]
        elif len(parts) >= 2 and parts[0] in {"shorts", "embed", "live", "v"}:
            candidate = parts[1]

    if candidate and VIDEO_ID_RE.match(candidate):
        return candidate
    raise InvalidInputError(
        f"Not a valid YouTube video URL or ID: {value[:80]!r}",
        next_step="Pass a youtube.com/watch?v=..., youtu.be/..., /shorts/... or 11-character ID.",
    )


def parse_channel_ref(value: str) -> tuple[str, str]:
    """Classify a channel reference. Returns ("id", "UC...") or ("handle", "@name")."""
    text = _clean(value)
    if CHANNEL_ID_RE.match(text):
        return "id", text
    if HANDLE_RE.match(text):
        return "handle", text

    url = urlparse(text if "://" in text else f"https://{text}")
    if (url.hostname or "").lower() in _YOUTUBE_HOSTS:
        parts = [p for p in url.path.split("/") if p]
        if len(parts) >= 2 and parts[0] == "channel" and CHANNEL_ID_RE.match(parts[1]):
            return "id", parts[1]
        if parts and HANDLE_RE.match(parts[0]):
            return "handle", parts[0]

    raise InvalidInputError(
        f"Not a valid YouTube channel URL, @handle or ID: {value[:80]!r}",
        next_step="Pass a youtube.com/@handle URL, an @handle, or a UC... channel ID.",
    )


def _clean(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise InvalidInputError("Empty input.", next_step="Pass a YouTube URL or ID.")
    if len(value) > _MAX_INPUT_LEN:
        raise InvalidInputError("Input is too long.", next_step="Pass a single URL or ID.")
    return value.strip()
