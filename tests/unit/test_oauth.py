"""TQ-4: OAuth scope transitions and credential lifecycle (FR-6)."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from google.auth.exceptions import RefreshError

from yti_mcp.cli import main
from yti_mcp.errors import AuthRequiredError, InvalidInputError, ReauthRequiredError, UpstreamError
from yti_mcp.oauth import MANAGE, READ, OAuth


@pytest.fixture
def keyring_store(monkeypatch: pytest.MonkeyPatch) -> dict[tuple[str, str], str]:
    store: dict[tuple[str, str], str] = {}

    def get_password(service: str, account: str) -> str | None:
        return store.get((service, account))

    def set_password(service: str, account: str, value: str) -> None:
        store[(service, account)] = value

    def delete_password(service: str, account: str) -> None:
        del store[(service, account)]

    monkeypatch.setattr("yti_mcp.oauth.keyring.get_password", get_password)
    monkeypatch.setattr("yti_mcp.oauth.keyring.set_password", set_password)
    monkeypatch.setattr("yti_mcp.oauth.keyring.delete_password", delete_password)
    return store


def _credentials(scopes: list[str]) -> SimpleNamespace:
    return SimpleNamespace(
        granted_scopes=scopes,
        scopes=scopes,
        refresh_token="refresh-token",
        to_json=lambda: json.dumps(
            {"token": "access-token", "refresh_token": "refresh-token", "scopes": scopes}
        ),
    )


def _stub_flow(
    monkeypatch: pytest.MonkeyPatch,
    credentials: SimpleNamespace,
) -> dict[str, Any]:
    calls: dict[str, Any] = {}

    class Flow:
        def run_local_server(self, **kwargs: Any) -> SimpleNamespace:
            calls["server"] = kwargs
            return credentials

    def from_client_config(*args: Any, **kwargs: Any) -> Flow:
        calls["factory"] = (args, kwargs)
        return Flow()

    monkeypatch.setattr("yti_mcp.oauth.InstalledAppFlow.from_client_config", from_client_config)
    return calls


def test_login_requests_read_scope_and_stores_credentials(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    keyring_store: dict[tuple[str, str], str],
) -> None:
    client_file = tmp_path / "client.json"
    client_file.write_text('{"installed": {"client_id": "test-client"}}', encoding="utf-8")
    monkeypatch.setenv("YTI_OAUTH_CLIENT_FILE", str(client_file))
    calls = _stub_flow(monkeypatch, _credentials([READ]))
    oauth = OAuth(tmp_path / "data")

    oauth.login()

    args, kwargs = calls["factory"]
    assert args[1] == [READ]
    assert kwargs["autogenerate_code_verifier"] is True
    assert calls["server"] == {
        "host": "127.0.0.1",
        "port": 0,
        "access_type": "offline",
        "prompt": "consent",
        "timeout_seconds": 180,
    }
    assert oauth.load() == {
        "credentials": {
            "token": "access-token",
            "refresh_token": "refresh-token",
            "scopes": [READ],
        },
        "granted": [READ],
    }
    assert len(keyring_store) == 1


def test_manage_scope_requires_a_pending_write_upgrade(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    keyring_store: dict[tuple[str, str], str],
) -> None:
    oauth = OAuth(tmp_path / "data")
    oauth.save({"credentials": {"refresh_token": "refresh-token"}, "granted": [READ]})

    with pytest.raises(InvalidInputError):
        oauth.login(upgrade=True)

    with pytest.raises(AuthRequiredError):
        oauth.token(manage=True)
    assert oauth.load()["upgrade_requested"] is True

    client_file = tmp_path / "client.json"
    client_file.write_text('{"installed": {"client_id": "test-client"}}', encoding="utf-8")
    monkeypatch.setenv("YTI_OAUTH_CLIENT_FILE", str(client_file))
    calls = _stub_flow(monkeypatch, _credentials([READ, MANAGE]))

    oauth.login(upgrade=True)

    args, _ = calls["factory"]
    assert args[1] == [READ, MANAGE]
    assert oauth.load()["granted"] == [READ, MANAGE]
    assert "upgrade_requested" not in oauth.load()


@pytest.mark.parametrize("failure", ["server", "timeout", "invalid-response"])
def test_logout_deletes_local_credentials_on_revocation_failure(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    keyring_store: dict[tuple[str, str], str],
    failure: str,
) -> None:
    oauth = OAuth(tmp_path)
    oauth.save({"credentials": {"refresh_token": "synthetic-refresh"}, "granted": [READ]})

    def revoke(*args: Any, **kwargs: Any) -> httpx.Response:
        if failure == "timeout":
            raise httpx.ReadTimeout("request timed out")
        if failure == "invalid-response":
            return httpx.Response(400, json=[])
        return httpx.Response(503)

    monkeypatch.setattr("yti_mcp.oauth.httpx.post", revoke)
    with pytest.raises(UpstreamError, match="signed out locally"):
        oauth.logout()

    assert not keyring_store


def test_logout_cli_reports_remote_failure_after_local_sign_out(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    keyring_store: dict[tuple[str, str], str],
) -> None:
    monkeypatch.setenv("YTI_DATA_DIR", str(tmp_path))
    OAuth(tmp_path).save({"credentials": {"refresh_token": "synthetic-refresh"}, "granted": [READ]})
    monkeypatch.setattr("yti_mcp.oauth.httpx.post", lambda *a, **kw: httpx.Response(503))

    assert main(["auth", "logout"]) == 1

    captured = capsys.readouterr()
    assert not keyring_store
    assert "signed out locally" in captured.err
    assert "Google Account" in captured.err
    assert "synthetic-refresh" not in captured.err + captured.out


def test_revoked_refresh_token_requires_sign_in_again(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    keyring_store: dict[tuple[str, str], str],
) -> None:
    oauth = OAuth(tmp_path)
    oauth.save(
        {
            "credentials": {
                "client_id": "synthetic-client",
                "client_secret": "synthetic-placeholder",
                "refresh_token": "synthetic-refresh",
            },
            "granted": [READ],
        }
    )

    def refresh(*args: Any) -> None:
        raise RefreshError("invalid_grant")

    monkeypatch.setattr("yti_mcp.oauth.Credentials.refresh", refresh)
    with pytest.raises(ReauthRequiredError) as error:
        oauth.token()

    assert error.value.next_step == "Run yti auth login again."


def test_logout_revokes_before_deleting_credentials(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    keyring_store: dict[tuple[str, str], str],
) -> None:
    oauth = OAuth(tmp_path / "data")
    oauth.save(
        {
            "credentials": {
                "access_token": "access-token",
                "refresh_token": "refresh-token",
            },
            "granted": [READ],
        }
    )
    calls: dict[str, Any] = {}

    def revoke(url: str, *, data: dict[str, str], timeout: int) -> SimpleNamespace:
        calls.update(url=url, data=data, timeout=timeout)
        return SimpleNamespace(status_code=200)

    monkeypatch.setattr("yti_mcp.oauth.httpx.post", revoke)

    oauth.logout()

    assert calls == {
        "url": "https://oauth2.googleapis.com/revoke",
        "data": {"token": "refresh-token"},
        "timeout": 10,
    }
    assert oauth.load() is None
    assert not keyring_store


def test_already_revoked_token_still_allows_local_sign_out(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    keyring_store: dict[tuple[str, str], str],
) -> None:
    oauth = OAuth(tmp_path)
    oauth.save({"credentials": {"token": "synthetic-access"}, "granted": [READ]})
    monkeypatch.setattr(
        "yti_mcp.oauth.httpx.post",
        lambda *a, **kw: httpx.Response(400, json={"error": "invalid_token"}),
    )

    oauth.logout()

    assert not keyring_store
