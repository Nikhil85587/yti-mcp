"""ISO 8601 duration parsing (SRS §6.2.2: a single tested function).

Unparseable values return ``None`` so the video is treated as unusable for duration
constraints, rather than silently defaulting to zero.
"""

from __future__ import annotations

import re

_DURATION_RE = re.compile(
    r"^P(?:(?P<weeks>\d+)W)?(?:(?P<days>\d+)D)?"
    r"(?:T(?=\d)(?:(?P<hours>\d+)H)?(?:(?P<minutes>\d+)M)?(?:(?P<seconds>\d+)S)?)?$"
)


def parse_iso8601_duration(value: str | None) -> int | None:
    """Convert e.g. ``PT1H2M10S`` to seconds (3730). Returns None if unparseable.

    Live streams that have not ended report ``P0D``; that parses to 0 and callers
    should treat 0 as "no usable duration".
    """
    if not value or not isinstance(value, str):
        return None
    match = _DURATION_RE.match(value.strip())
    if not match:
        return None
    parts = {k: int(v) for k, v in match.groupdict().items() if v is not None}
    if not parts:
        return None
    return (
        parts.get("weeks", 0) * 604800
        + parts.get("days", 0) * 86400
        + parts.get("hours", 0) * 3600
        + parts.get("minutes", 0) * 60
        + parts.get("seconds", 0)
    )
