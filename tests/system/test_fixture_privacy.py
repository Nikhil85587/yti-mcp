"""NFR-4 and SEC-5 checks for the synthetic fixture and application log boundary."""

import json
import re
from pathlib import Path
from typing import Never

import pytest

from tests.system.test_mcp_server import call
from yti_mcp.app import AppContext

EMAIL = re.compile(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}")
CREDENTIAL = re.compile(
    r'"(?:api_key|access_token|refresh_token|client_secret)"\s*:'
    r"|\bAIza[\w-]{35}\b|\bya29\.[\w-]+|\bgh[pousr]_[A-Za-z0-9]{25,}\b",
    re.IGNORECASE,
)


def test_committed_json_uses_synthetic_account_data(fixtures_dir: Path) -> None:
    for path in fixtures_dir.rglob("*.json"):
        contents = path.read_text(encoding="utf-8")
        assert not EMAIL.search(contents), path.relative_to(fixtures_dir)
        assert not CREDENTIAL.search(contents), path.relative_to(fixtures_dir)

    account_dir = fixtures_dir / "me"
    account = json.loads((account_dir / "channel.json").read_text(encoding="utf-8"))
    assert account["id"].startswith("UCfixture")
    assert account["snippet"]["title"] == "Test User"
    likes = json.loads((account_dir / "liked.json").read_text(encoding="utf-8"))
    assert likes and all(video_id.startswith("fixture") for video_id in likes)
    subscriptions = json.loads((account_dir / "subscriptions.json").read_text(encoding="utf-8"))
    assert subscriptions and all(
        entry["snippet"]["resourceId"]["channelId"].startswith("UCfixture")
        for entry in subscriptions
    )


async def test_unexpected_provider_error_keeps_private_data_out_of_logs(
    ctx: AppContext, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    marker = "fixture-private-account@example.invalid"

    def provider_failure(_ids: list[str]) -> Never:
        raise RuntimeError(marker)

    monkeypatch.setattr(ctx.provider, "get_videos", provider_failure)
    result = await call(ctx, "find_similar_videos", {"video": "fixtureVid1"})

    assert result["ok"] is False
    assert result["error"]["code"] == "internal_error"
    assert result["error"]["next_step"]
    assert "Unexpected error in tool find_similar_videos" in caplog.text
    assert marker not in caplog.text
    assert marker not in json.dumps(result)
