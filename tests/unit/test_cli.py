"""TQ-1: developer CLI (SRS §3.1)."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from yti_mcp.cli import main
from yti_mcp.providers.metadata_cache import MetadataCache
from yti_mcp.quota import QuotaLedger, QuotaManager


@pytest.fixture(autouse=True)
def data_dir(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    data = tmp_path / "yti-data"
    monkeypatch.setenv("YTI_DATA_DIR", str(data))
    monkeypatch.setenv("YTI_PROVIDER", "fixture")
    monkeypatch.setattr("yti_mcp.oauth.OAuth.load", lambda self: None)
    return data


def test_quota_prints_status_without_creating_files(
    data_dir: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["quota"]) == 0
    status = json.loads(capsys.readouterr().out)
    assert status["daily_share"] == 2000
    assert status["used"] == 0
    assert not data_dir.exists()


def test_quota_reads_the_live_ledger_even_in_fixture_mode(
    data_dir: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The server's env comes from the MCP client config, not the user's shell."""
    ledger = QuotaLedger(data_dir / "quota-ledger.sqlite3")
    QuotaManager(ledger).record_call("search.list")
    ledger.close()

    assert main(["quota"]) == 0
    status = json.loads(capsys.readouterr().out)
    assert status["used"] == 100


def test_purge_deletes_only_owned_files_and_keeps_ledger(data_dir: Path) -> None:
    data_dir.mkdir()
    for name in ("yti.sqlite3", "yti.sqlite3-wal", "yti.sqlite3-shm"):
        (data_dir / name).write_text("x")
    (data_dir / "quota-ledger.sqlite3").write_text("ledger")
    (data_dir / "someone-elses-file.txt").write_text("keep me")

    assert main(["purge", "--yes"]) == 0

    assert sorted(p.name for p in data_dir.iterdir()) == [
        "quota-ledger.sqlite3",
        "someone-elses-file.txt",
    ]


def test_cache_prune_without_running_server_keeps_quota_ledger(data_dir: Path) -> None:
    path = data_dir / "yti.sqlite3"
    cache = MetadataCache(path, clock=lambda: 1.0)
    cache.put("videos", {"expired": {"id": "expired"}})
    ledger = QuotaLedger(data_dir / "quota-ledger.sqlite3")
    QuotaManager(ledger).record_call("videos.list")
    ledger.close()

    assert main(["cache-prune"]) == 0

    with closing(sqlite3.connect(path)) as db:
        assert db.execute("SELECT COUNT(*) FROM public_metadata_cache").fetchone() == (0,)
    assert (data_dir / "quota-ledger.sqlite3").is_file()


def test_purge_with_nothing_to_delete(data_dir: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["purge", "--yes"]) == 0
    assert "Nothing to delete" in capsys.readouterr().out


def test_purge_asks_and_can_be_cancelled(data_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    data_dir.mkdir()
    (data_dir / "yti.sqlite3").write_text("x")
    monkeypatch.setattr("builtins.input", lambda _: "n")
    assert main(["purge"]) == 1
    assert (data_dir / "yti.sqlite3").exists()


def test_bad_setting_is_reported_cleanly(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("YTI_DAILY_SHARE", "lots")
    assert main(["quota"]) == 1
    err = capsys.readouterr().err
    assert "YTI_DAILY_SHARE" in err
    assert "environment variable" in err


def test_fixture_auth_status() -> None:
    assert main(["auth", "status"]) == 0
