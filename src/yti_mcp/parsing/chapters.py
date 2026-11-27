"""Parse the chapter list from a video description (FR-8.1).

YouTube only treats timestamps as chapters when the first one is 0:00, there are at
least three, and they increase. We apply the same rules so we never report chapters
that YouTube itself would not show.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# The (?!:?\d) lookahead stops a bare "1:23:45" line from being split into a timestamp
# "1:23" and a title "45".
_LINE_RE = re.compile(
    r"\s*(?:[-*•▶]\s*)?\(?(?P<ts>(?:\d{1,2}:)?\d{1,2}:\d{2})(?!:?\d)\)?\s*"
    r"(?:[-–—:|]\s*)?(?P<title>\S.*?)\s*"
)
_MAX_TITLE_LEN = 200


@dataclass(frozen=True)
class Chapter:
    start_seconds: int
    title: str


def parse_chapters(description: str | None) -> list[Chapter]:
    if not description:
        return []
    chapters: list[Chapter] = []
    for line in description.splitlines():
        match = _LINE_RE.fullmatch(line)
        if not match:
            continue
        start = _to_seconds(match.group("ts"))
        if start is None:
            continue
        chapters.append(Chapter(start, match.group("title")[:_MAX_TITLE_LEN]))

    if len(chapters) < 3 or chapters[0].start_seconds != 0:
        return []
    starts = [c.start_seconds for c in chapters]
    if any(b <= a for a, b in zip(starts, starts[1:], strict=False)):
        return []
    return chapters


def _to_seconds(ts: str) -> int | None:
    parts = [int(p) for p in ts.split(":")]
    if any(p >= 60 for p in parts[1:]):
        return None
    seconds = 0
    for p in parts:
        seconds = seconds * 60 + p
    return seconds
