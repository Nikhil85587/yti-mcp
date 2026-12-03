"""Application context: wires settings, the provider and the quota manager together.

Tools receive an ``AppContext`` instead of reaching for globals, so tests can build one
with a fixture provider and an in-memory ledger.
"""

from __future__ import annotations

import sqlite3
import threading
from _thread import LockType
from dataclasses import dataclass, field
from time import monotonic

from yti_mcp.config import Settings
from yti_mcp.providers import FixtureProvider, LiveProvider, YouTubeProvider
from yti_mcp.providers.metadata_cache import MetadataCache
from yti_mcp.quota import QuotaLedger, QuotaManager


@dataclass
class AppContext:
    settings: Settings
    provider: YouTubeProvider
    quota: QuotaManager
    _categories: dict[str, str] | None = field(default=None, repr=False)

    proposal_database: sqlite3.Connection | None = field(default=None, repr=False)
    proposal_lock: LockType = field(default_factory=threading.Lock, repr=False)
    _categories_fetched: float = field(default=0.0, repr=False)

    @property
    def categories_cached(self) -> bool:
        return self._categories is not None and monotonic() - self._categories_fetched < 86400

    def category_name(self, category_id: str | None) -> str | None:
        """Category name for the configured region (SRS §6.4). The list is fetched once
        per process (1 unit) and kept; a failed fetch is not cached, so it is retried.

        Raises ``YTIError`` if the list cannot be fetched. Callers that treat the name as
        optional catch it and add a warning.
        """
        if category_id is None:
            return None
        categories = self._categories
        if categories is None or monotonic() - self._categories_fetched >= 86400:
            categories = self.provider.list_video_categories(self.settings.region)
            self._categories = categories
            self._categories_fetched = monotonic()
        return categories.get(category_id)


def build_context(settings: Settings | None = None) -> AppContext:
    settings = settings or Settings.from_env()
    if settings.provider == "live":
        ledger = QuotaLedger(settings.ledger_path)
    else:
        # Fixture calls cost nothing real, so keep them out of the persistent ledger.
        ledger = QuotaLedger(":memory:")
    quota = QuotaManager(
        ledger, daily_share=settings.daily_share, playlist_reserve=settings.playlist_reserve
    )
    provider: YouTubeProvider
    if settings.provider == "live":
        from yti_mcp.oauth import OAuth

        oauth = OAuth(settings.data_dir)
        metadata_cache = (
            MetadataCache(settings.db_path)
            if settings.persistent_cache and settings.api_key
            else None
        )
        provider = LiveProvider(
            token_provider=oauth.token,
            write_token_provider=lambda: oauth.token(manage=True),
            api_key=settings.api_key,
            on_call=quota.record_call,
            timeout=settings.request_timeout,
            metadata_cache=metadata_cache,
        )
    else:
        provider = FixtureProvider(settings.fixtures_dir, on_call=quota.record_call)
    return AppContext(settings=settings, provider=provider, quota=quota)
