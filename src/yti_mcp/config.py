"""Runtime settings, read from environment variables (never from the repository)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_FIXTURES_DIR = Path(__file__).resolve().parents[2] / "tests" / "fixtures"


@dataclass(frozen=True)
class Settings:
    provider: str = "fixture"  # "fixture" (CI / local-check) or "live"
    fixtures_dir: Path = field(default=DEFAULT_FIXTURES_DIR)
    daily_share: int = 2000  # CON-2: per-installation share of the 10,000-unit project quota
    playlist_reserve: int = 1000  # FR-7.4
    region: str = "IN"  # SRS Section 6.4

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            provider=os.environ.get("YTI_PROVIDER", "fixture"),
            fixtures_dir=Path(os.environ.get("YTI_FIXTURES_DIR", str(DEFAULT_FIXTURES_DIR))),
            daily_share=int(os.environ.get("YTI_DAILY_SHARE", "2000")),
            playlist_reserve=int(os.environ.get("YTI_PLAYLIST_RESERVE", "1000")),
            region=os.environ.get("YTI_REGION", "IN"),
        )
