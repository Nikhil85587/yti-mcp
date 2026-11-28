"""TQ-4: OAuth scope transitions and credential lifecycle (FR-6)."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from yti_mcp.errors import AuthRequiredError, InvalidInputError, UpstreamError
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


def test_logout_keeps_credentials_if_revocation_is_not_confirmed(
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
    monkeypatch.setattr(
        "yti_mcp.oauth.httpx.post",
        lambda *args, **kwargs: SimpleNamespace(status_code=503),
    )

    with pytest.raises(UpstreamError):
        oauth.logout()

    assert oauth.load() is not None
    assert len(keyring_store) == 1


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
