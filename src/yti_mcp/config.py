"""Runtime settings, read from environment variables (never from the repository, CON-8)."""

from __future__ import annotations

import math
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from yti_mcp.errors import InvalidInputError

REPO_FIXTURES_DIR = Path(__file__).resolve().parents[2] / "tests" / "fixtures"
DEFAULT_DATA_DIR = Path.home() / ".yti-mcp"
DEFAULT_VIDEO_WEIGHTS = (0.50, 0.20, 0.15, 0.10, 0.05)
PROJECT_DAILY_QUOTA = 10_000  # CON-2: default quota of the team's one Google Cloud project


@dataclass(frozen=True)
class Settings:
    provider: str = "fixture"  # "fixture" (CI, local-check) or "live"
    fixtures_dir: Path = field(default=REPO_FIXTURES_DIR)
    data_dir: Path = field(default=DEFAULT_DATA_DIR)  # SQLite ledger/cache (never in the repo)
    api_key: str | None = field(default=None, repr=False)  # live provider only; never logged
    daily_share: int = 2000  # CON-2: this installation's share of 10,000 units/day
    playlist_reserve: int = 1000  # FR-7.4
    region: str = "IN"  # SRS §6.4
    request_timeout: float = 10.0  # SRS §3.4

    video_weights: tuple[float, ...] = DEFAULT_VIDEO_WEIGHTS
    persistent_cache: bool = False

    @property
    def ledger_path(self) -> Path:
        """Quota ledger (FR-7.2). Kept by ``yti purge`` so today's usage stays correct."""
        return self.data_dir / "quota-ledger.sqlite3"

    @property
    def db_path(self) -> Path:
        """Cache and proposals (#7, FR-5.6). Deleted by ``yti purge``."""
        return self.data_dir / "yti.sqlite3"

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> Settings:
        env = dict(os.environ if env is None else env)
        provider = env.get("YTI_PROVIDER", "fixture").strip().lower()
        if provider not in {"fixture", "live"}:
            raise _config_error(f"YTI_PROVIDER must be 'fixture' or 'live', not {provider!r}.")

        daily_share = _int(env, "YTI_DAILY_SHARE", 2000)
        if daily_share > PROJECT_DAILY_QUOTA:
            raise _config_error(
                f"YTI_DAILY_SHARE cannot exceed the project's {PROJECT_DAILY_QUOTA:,} units "
                "(CON-2)."
            )
        playlist_reserve = _int(env, "YTI_PLAYLIST_RESERVE", 1000)
        if playlist_reserve > daily_share:
            raise _config_error(
                "YTI_PLAYLIST_RESERVE cannot be larger than YTI_DAILY_SHARE, or no read-only "
                "tool could ever run."
            )
        region = env.get("YTI_REGION", "IN").strip().upper()
        if not re.fullmatch(r"[A-Z]{2}", region):
            raise _config_error(f"YTI_REGION must be a 2-letter country code, not {region!r}.")

        api_key = (env.get("YTI_API_KEY") or "").strip() or None
        persistent_cache = env.get("YTI_PERSISTENT_CACHE", "0").strip()
        if persistent_cache not in {"0", "1"}:
            raise _config_error("YTI_PERSISTENT_CACHE must be 0 or 1.")
        return cls(
            provider=provider,
            video_weights=_weights(env),
            fixtures_dir=Path(env.get("YTI_FIXTURES_DIR", str(REPO_FIXTURES_DIR))).expanduser(),
            data_dir=Path(env.get("YTI_DATA_DIR", str(DEFAULT_DATA_DIR))).expanduser(),
            api_key=api_key,
            daily_share=daily_share,
            playlist_reserve=playlist_reserve,
            region=region,
            persistent_cache=persistent_cache == "1",
        )


def _config_error(message: str) -> InvalidInputError:
    return InvalidInputError(
        message,
        next_step="Fix this environment variable in your MCP client or shell, then restart.",
    )


def _int(env: dict[str, str], key: str, default: int) -> int:
    raw = env.get(key)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise _config_error(f"{key} must be a whole number, not {raw!r}.") from exc
    if value < 0:
        raise _config_error(f"{key} must not be negative.")
    return value


def _weights(env: dict[str, str]) -> tuple[float, ...]:
    raw = env.get("YTI_VIDEO_WEIGHTS")
    if raw is None:
        return DEFAULT_VIDEO_WEIGHTS
    try:
        weights = tuple(float(item) for item in raw.split(","))
    except ValueError:
        weights = ()
    if (
        len(weights) != 5
        or any(not math.isfinite(w) or w < 0 for w in weights)
        or not math.isclose(sum(weights), 1.0)
    ):
        raise _config_error("YTI_VIDEO_WEIGHTS needs five nonnegative weights summing to one.")
    return weights
