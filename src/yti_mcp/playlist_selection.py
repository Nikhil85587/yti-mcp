"""FR-5: rank eligible videos and select an ordered, feasible proposal."""

import math
import os
from collections import Counter

from yti_mcp.app import AppContext
from yti_mcp.errors import InvalidInputError
from yti_mcp.models import PlaylistConstraints, Video
from yti_mcp.parsing import extract_video_id, parse_channel_ref
from yti_mcp.similarity import is_short, rank_videos


def choose(ctx: AppContext, c: PlaylistConstraints) -> list[tuple[Video, float]]:
    refs = [parse_channel_ref(value) for value in c.exclude_channels]
    supplied = [extract_video_id(value) for value in c.candidate_video_ids]
    excluded = {extract_video_id(value) for value in c.exclude_videos}
    methods = ["channels.list" for ref in refs if ref.kind == "handle"]
    methods += ["videos.list"] if supplied else ["search.list", "videos.list"]
    ctx.quota.preflight(methods, tool="build_playlist_proposal")
    channels = {ref.value for ref in refs if ref.kind != "handle"}
    for ref in refs:
        if ref.kind == "handle" and (channel := ctx.provider.resolve_handle(ref.value)):
            channels.add(channel.id)
    ids = supplied or ctx.provider.search_videos(c.topic, relevance_language=c.language)
    videos = {}
    for v in ctx.provider.get_videos(ids):
        lang = (v.default_audio_language or v.default_language or "").casefold()
        if (
            v.id in excluded
            or v.channel_id in channels
            or v.privacy_status == "private"
            or not v.duration_seconds
            or (c.max_video_minutes and v.duration_seconds > 60 * c.max_video_minutes)
            or (v.view_count is not None and v.view_count < 100)
            or (not c.include_shorts and is_short(v))
            or (
                c.language
                and lang != c.language.casefold()
                and not lang.startswith(c.language.casefold() + "-")
            )
        ):
            continue
        videos[v.id] = v
    seed = Video("", c.topic, "", "", "")
    rows = [
        (videos[m.id], m.score) for m in rank_videos(seed, list(videos.values()), (1, 0, 0, 0, 0))
    ]
    try:
        tolerance = float(os.environ.get("YTI_PLAYLIST_TOLERANCE", "0.10"))
        if not 0 <= tolerance <= 1:
            raise ValueError
    except ValueError as exc:
        raise InvalidInputError("YTI_PLAYLIST_TOLERANCE must be between zero and one.") from exc
    target = (c.total_minutes or 0) * 60
    low, high = (
        (math.ceil(target * (1 - tolerance)), math.floor(target * (1 + tolerance)))
        if target
        else (0, 10**9)
    )
    sizes = (
        [c.video_count]
        if c.video_count
        else list(range(min(len(rows), 19 if target else 10), 0, -1))
    )
    visits = 0

    def attempt(size: int, cap: int) -> list[tuple[Video, float]]:
        counts: Counter[str] = Counter()
        chosen: list[tuple[Video, float]] = []

        def search(start: int, total: int) -> bool:
            nonlocal visits
            visits += 1
            if visits > 250000:
                raise InvalidInputError(
                    "Selection search limit reached.",
                    next_step="Narrow the candidates or adjust the runtime.",
                )
            left = size - len(chosen)
            if left == 0:
                return low <= total <= high
            durations = sorted(
                v.duration_seconds or 0 for v, _ in rows[start:] if counts[v.channel_id] < cap
            )
            if (
                len(durations) < left
                or total + sum(durations[:left]) > high
                or total + sum(durations[-left:]) < low
            ):
                return False
            for i in range(start, len(rows) - left + 1):
                video, score = rows[i]
                if counts[video.channel_id] >= cap:
                    continue
                chosen.append((video, score))
                counts[video.channel_id] += 1
                if search(i + 1, total + (video.duration_seconds or 0)):
                    return True
                counts[video.channel_id] -= 1
                chosen.pop()
            return False

        return chosen if search(0, 0) else []

    for size in sizes:
        for cap in (math.ceil(size / 3), size):
            if result := attempt(size, cap):
                return result
    raise InvalidInputError(
        "No selection fits these constraints.",
        next_step="Adjust the duration, count or candidates and request a new proposal.",
    )
