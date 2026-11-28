"""FR-1 / FR-2: metadata similarity features (ADR-0003)."""

import math
import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import zip_longest

from yti_mcp.models import Video

WORDS = re.compile(r"[^\W_]+", re.UNICODE)
STOP_WORDS = frozenset("and or of to the in for a an is on with from by".split())


def search_terms(*fields: str) -> str:
    """Interleave searchable terms so long descriptions cannot crowd out tags or titles."""
    groups = [WORDS.findall(field.casefold()) for field in fields]
    terms = dict.fromkeys(
        word for row in zip_longest(*groups) for word in row if word and word not in STOP_WORDS
    )
    return " ".join(list(terms)[:12])[:200]


def text_scores(seed: str, candidates: list[str]) -> list[float]:
    counts = [Counter(WORDS.findall(doc.casefold())) for doc in [seed, *candidates]]
    frequencies: Counter[str] = Counter()
    for doc in counts:
        frequencies.update(doc.keys())
    idf = {word: 1 + math.log((1 + len(counts)) / (1 + df)) for word, df in frequencies.items()}
    vectors = [{word: count * idf[word] for word, count in doc.items()} for doc in counts]
    norms = [math.sqrt(sum(v * v for v in vec.values())) for vec in vectors]
    seed_vector = vectors[0]
    scores = []
    for vec, norm in zip(vectors[1:], norms[1:], strict=True):
        dot = sum(value * seed_vector.get(word, 0) for word, value in vec.items())
        scores.append(min(1.0, dot / (norms[0] * norm)) if norms[0] and norm else 0.0)
    return scores


def overlap(first: Sequence[str], second: Sequence[str]) -> float:
    left, right = set(first), set(second)
    return len(left & right) / len(left | right) if left or right else 0.0


def proximity(first: float | None, second: float | None) -> float:
    if not first or not second:
        return 0.0
    return min(first, second) / max(first, second)


@dataclass
class Match:
    id: str
    features: dict[str, float]

    @property
    def score(self) -> float:
        return round(sum(self.features.values()), 12)

    def explanation(self) -> list[dict[str, float | str]]:
        top = sorted(self.features, key=self.features.__getitem__, reverse=True)[:3]
        return [{"feature": name, "contribution": round(self.features[name], 6)} for name in top]


def video_text(video: Video) -> str:
    return " ".join((video.title, video.description, *video.tags))


def is_short(video: Video) -> bool:
    return (
        video.duration_seconds is not None
        and video.duration_seconds <= 180
        or re.search(r"#shorts\b", video_text(video), re.IGNORECASE) is not None
    )


def engagement(video: Video) -> float | None:
    if video.like_count is None or video.comment_count is None or not video.view_count:
        return None
    return (video.like_count + video.comment_count) / video.view_count


def rank_videos(seed: Video, videos: list[Video], weights: tuple[float, ...]) -> list[Match]:
    """Score eligible videos, then resolve near ties within anchored groups (FR-1.10)."""
    scores = text_scores(video_text(seed), [video_text(v) for v in videos])
    matches = []
    rates: dict[str, float] = {}
    for v, text in zip(videos, scores, strict=True):
        features = {
            "text": text * weights[0],
            "topics": overlap(seed.topic_categories, v.topic_categories) * weights[1],
            "category": float(bool(seed.category_id) and seed.category_id == v.category_id)
            * weights[2],
            "duration": proximity(seed.duration_seconds, v.duration_seconds) * weights[3],
            "channel": float(bool(seed.channel_id) and seed.channel_id == v.channel_id)
            * weights[4],
        }
        matches.append(Match(v.id, features))
        rate = engagement(v)
        if rate is not None:
            rates[v.id] = rate
    matches.sort(key=lambda m: (-m.score, m.id))
    ranked: list[Match] = []
    start = 0
    while start < len(matches):
        end = start + 1
        while end < len(matches) and round(matches[start].score - matches[end].score, 12) <= 0.02:
            end += 1
        group = matches[start:end]
        visible = iter(
            sorted((m for m in group if m.id in rates), key=lambda m: rates[m.id], reverse=True)
        )
        ranked.extend(next(visible) if m.id in rates else m for m in group)
        start = end
    return ranked
