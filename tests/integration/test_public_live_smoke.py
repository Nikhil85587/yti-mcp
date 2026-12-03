"""TQ-5: opt-in, two-unit smoke check against public YouTube metadata."""

from dataclasses import replace
from pathlib import Path

import pytest

from yti_mcp.app import build_context
from yti_mcp.config import Settings
from yti_mcp.providers import LiveProvider
from yti_mcp.tools.video import get_video_details

PUBLIC_VIDEO_ID = "jNQXAC9IVRw"


@pytest.mark.live
def test_public_metadata_and_quota_charge(tmp_path: Path) -> None:
    settings = Settings.from_env()
    if settings.provider != "live" or not settings.api_key:
        pytest.skip("Set YTI_PROVIDER=live and configure YTI_API_KEY to run this check.")
    ctx = build_context(
        replace(
            settings,
            data_dir=tmp_path,
            daily_share=2,
            playlist_reserve=0,
            persistent_cache=False,
        )
    )
    provider = ctx.provider
    assert isinstance(provider, LiveProvider)
    try:
        result = get_video_details(ctx, PUBLIC_VIDEO_ID)

        assert result["ok"], result.get("error")
        assert result["data"]["video"]["id"] == PUBLIC_VIDEO_ID
        assert result["data"]["metadata_only"] is True
        assert result["warnings"] is not None
        assert "The category name could not be loaded." not in result["warnings"]
        assert ctx.quota.used_today() == 2
    finally:
        provider.close()
        ctx.quota.ledger.close()
