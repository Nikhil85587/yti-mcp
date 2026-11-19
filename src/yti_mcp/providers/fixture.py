"""Provider backed by recorded JSON fixtures (TQ-5). Never touches the network."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from yti_mcp.providers.base import Resource


class FixtureProvider:
    def __init__(self, fixtures_dir: Path) -> None:
        self.fixtures_dir = fixtures_dir

    def _load(self, kind: str, resource_id: str) -> Resource | None:
        path = self.fixtures_dir / kind / f"{resource_id}.json"
        if not path.is_file():
            return None
        data: Resource = json.loads(path.read_text(encoding="utf-8"))
        return data

    def get_videos(self, video_ids: list[str]) -> list[Resource]:
        return [v for v in (self._load("videos", i) for i in video_ids) if v is not None]

    def get_channels(self, channel_ids: list[str]) -> list[Resource]:
        return [c for c in (self._load("channels", i) for i in channel_ids) if c is not None]

    def search_videos(self, query: str, *, max_results: int = 50, **filters: Any) -> list[str]:
        folder = self.fixtures_dir / "videos"
        return sorted(p.stem for p in folder.glob("*.json"))[:max_results]
