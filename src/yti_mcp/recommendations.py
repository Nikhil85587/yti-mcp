"""FR-3 recommendations from a bounded account profile."""

import math
from collections import Counter

from yti_mcp.app import AppContext
from yti_mcp.models import ToolResult, Video
from yti_mcp.personal_library import read_library
from yti_mcp.quota import RECOMMENDATION_CATEGORY_LIMIT, plan_for_tool
from yti_mcp.similarity import STOP_WORDS, WORDS, engagement, is_short, video_text
from yti_mcp.tools.common import UNTRUSTED_NOTE


def centroid_scores(profile: list[str], candidates: list[str]) -> list[float]:
    """Average unit-length TF-IDF profile vectors in the shared corpus."""
    docs = [
        Counter(w for w in WORDS.findall(s.lower()) if w not in STOP_WORDS)
        for s in [*profile, *candidates]
    ]
    df: Counter[str] = Counter()
    for doc in docs:
        df.update(doc.keys())
    vectors = []
    for doc in docs:
        weights = {w: n * (1 + math.log((1 + len(docs)) / (1 + df[w]))) for w, n in doc.items()}
        norm = math.sqrt(sum(x * x for x in weights.values())) or 1
        vectors.append({w: x / norm for w, x in weights.items()})
    center: Counter[str] = Counter()
    for vector in vectors[: len(profile)]:
        center.update(vector)
    norm = math.sqrt(sum(x * x for x in center.values())) or 1
    return [
        sum(x * center[w] for w, x in vector.items()) / norm for vector in vectors[len(profile) :]
    ]


def recommend(ctx: AppContext, limit: int) -> ToolResult:
    ctx.quota.preflight(plan_for_tool("recommend_videos"), tool="recommend_videos")
    provider = ctx.provider
    library = read_library(provider)
    known = set(library.videos) | {i.video_id for i in library.additions}
    profile = [video_text(v) for v in library.videos.values()]
    profile.extend(s.channel_title for s in library.subscriptions)
    if not any(profile):
        return ToolResult(
            {"videos": [], "cold_start": True},
            "No profile data. Try find_similar_videos with a seed video.",
        )
    terms = Counter(w for s in profile for w in WORDS.findall(s.lower()) if w not in STOP_WORDS)
    categories = Counter(v.category_id for v in library.videos.values() if v.category_id)
    channels = Counter(v.channel_id for v in library.videos.values())
    channels.update(s.channel_id for s in library.subscriptions)
    query = " ".join(w for w, _ in terms.most_common(8))[:200]
    ids: list[str] = []
    if query:
        leading: list[str | None] = [
            category for category, _ in categories.most_common(RECOMMENDATION_CATEGORY_LIMIT)
        ]
        for category in leading or [None]:
            ids.extend(provider.search_videos(query, category_id=category))
    for channel in provider.get_channels([s.channel_id for s in library.subscriptions[:25]]):
        if channel.uploads_playlist_id:
            ids.extend(
                i.video_id
                for i in provider.list_playlist_items(channel.uploads_playlist_id, max_results=5)
            )
    videos = [
        v
        for v in provider.get_videos(list(dict.fromkeys(i for i in ids if i not in known)))
        if not is_short(v)
        and v.privacy_status != "private"
        and (v.view_count is None or v.view_count >= 100)
    ]
    scores = centroid_scores(profile, [video_text(v) for v in videos])
    ranked = []
    for video, text in zip(videos, scores, strict=True):
        features = {
            "profile text": 0.6 * text,
            "category preference": 0.25
            * categories[video.category_id or ""]
            / max(categories.values(), default=1),
            "channel preference": 0.15
            * channels[video.channel_id]
            / max(channels.values(), default=1),
        }
        ranked.append((video, sum(features.values()), max(features, key=features.__getitem__)))
    ranked.sort(key=lambda row: (-row[1], row[0].id))
    ordered: list[tuple[Video, float, str]] = []
    while ranked:
        cutoff = ranked[0][1] - 0.020000000001
        end = next((i for i, row in enumerate(ranked) if row[1] < cutoff), len(ranked))
        group, ranked = ranked[:end], ranked[end:]
        visible = iter(
            sorted(
                (r for r in group if engagement(r[0]) is not None),
                key=lambda r: engagement(r[0]) or 0,
                reverse=True,
            )
        )
        ordered.extend(next(visible) if engagement(r[0]) is not None else r for r in group)
    counts: Counter[str] = Counter()
    kept, deferred = [], []
    for row in ordered:
        channel_id = row[0].channel_id
        if counts[channel_id] < math.ceil(limit / 3):
            kept.append(row)
            counts[channel_id] += 1
        else:
            deferred.append(row)
    selected = (kept + deferred)[:limit]
    relaxed = len(selected) > len(kept)
    rows = [
        {
            "id": v.id,
            "url": v.url,
            "title": v.title,
            "channel_id": v.channel_id,
            "score": score,
            "reason": f"Strongest profile signal: {reason}.",
        }
        for v, score, reason in selected
    ]
    return ToolResult(
        {"videos": rows, "relaxation_applied": relaxed, "untrusted_note": UNTRUSTED_NOTE},
        f"Found {len(rows)} recommendations.",
        ["Channel cap relaxed to fill the list."] if relaxed else [],
    )
