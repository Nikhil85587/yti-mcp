"""Shared test fixtures. Everything here is offline (TQ-5)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

from yti_mcp.app import AppContext
from yti_mcp.config import Settings
from yti_mcp.errors import YTIError
from yti_mcp.providers import FixtureProvider
from yti_mcp.quota import QuotaLedger, QuotaManager

FIXTURES = Path(__file__).parent / "fixtures"

MakeContext = Callable[..., AppContext]


@pytest.fixture
def fixtures_dir() -> Path:
    return FIXTURES


@pytest.fixture
def make_context() -> MakeContext:
    """Build an AppContext with a fixture provider and an in-memory quota ledger."""

    def _make(
        *,
        daily_share: int = 2000,
        playlist_reserve: int = 1000,
        signed_in: bool = True,
        failures: dict[str, YTIError] | None = None,
    ) -> AppContext:
        settings = Settings(fixtures_dir=FIXTURES, daily_share=daily_share)
        quota = QuotaManager(
            QuotaLedger(":memory:"), daily_share=daily_share, playlist_reserve=playlist_reserve
        )
        provider = FixtureProvider(
            FIXTURES, on_call=quota.record_call, signed_in=signed_in, failures=failures
        )
        return AppContext(settings=settings, provider=provider, quota=quota)

    return _make


@pytest.fixture
def ctx(make_context: MakeContext) -> AppContext:
    return make_context()


def provider_calls(context: AppContext) -> list[str]:
    provider = context.provider
    assert isinstance(provider, FixtureProvider)
    return provider.calls
