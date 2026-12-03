"""FR-6: desktop OAuth with PKCE, incremental permissions and OS-keyring storage."""

import hashlib
import json
import os
from pathlib import Path
from typing import Any

import httpx
import keyring
from google.auth.exceptions import RefreshError, TransportError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from keyring.errors import KeyringError

from yti_mcp.errors import AuthRequiredError, InvalidInputError, ReauthRequiredError, UpstreamError

READ = "https://www.googleapis.com/auth/youtube.readonly"
MANAGE = "https://www.googleapis.com/auth/youtube"


class OAuth:
    def __init__(self, data_dir: Path) -> None:
        self.account = hashlib.sha256(str(data_dir.resolve()).encode()).hexdigest()
        self.service = "yti-mcp.youtube"

    def load(self) -> dict[str, Any] | None:
        try:
            raw = keyring.get_password(self.service, self.account)
        except KeyringError as exc:
            raise AuthRequiredError(
                "Secure credential storage is unavailable.",
                next_step="Unlock or configure the OS keyring and retry.",
            ) from exc
        return json.loads(raw) if raw else None

    def save(self, record: dict[str, Any]) -> None:
        try:
            keyring.set_password(self.service, self.account, json.dumps(record))
        except KeyringError as exc:
            raise AuthRequiredError("Could not store credentials in the OS keyring.") from exc

    def login(self, upgrade: bool = False) -> None:
        old = self.load()
        if upgrade and not (old and old.get("upgrade_requested")):
            raise InvalidInputError(
                "Approve a playlist creation before requesting manage permission."
            )
        filename = os.environ.get("YTI_OAUTH_CLIENT_FILE", "")
        if not filename:
            raise InvalidInputError("Set YTI_OAUTH_CLIENT_FILE to your desktop OAuth client JSON.")
        scopes = [READ, MANAGE] if upgrade else [READ]
        try:
            config = json.loads(Path(filename).read_text(encoding="utf-8"))
            if "installed" not in config:
                raise ValueError
            flow = InstalledAppFlow.from_client_config(
                config, scopes, autogenerate_code_verifier=True
            )
            creds = flow.run_local_server(
                host="127.0.0.1",
                port=0,
                access_type="offline",
                prompt="consent",
                timeout_seconds=180,
            )
        except (OSError, ValueError, KeyError) as exc:
            raise InvalidInputError(
                "Could not complete desktop authorization.",
                next_step="Check the desktop client file and repeat the browser consent flow.",
            ) from exc
        granted = list(creds.granted_scopes or creds.scopes or [])
        if not creds.refresh_token or not set(scopes).issubset(granted):
            raise AuthRequiredError("The requested offline permissions were not granted.")
        self.save({"credentials": json.loads(creds.to_json()), "granted": granted})

    def token(self, manage: bool = False) -> str:
        record = self.load()
        if not record:
            raise AuthRequiredError("Sign in using yti auth login.")
        if manage and MANAGE not in record["granted"]:
            record["upgrade_requested"] = True
            self.save(record)
            raise AuthRequiredError(
                "Playlist creation needs additional consent.",
                next_step="Run yti auth login --manage as the same user and approve again.",
            )
        creds = Credentials.from_authorized_user_info(record["credentials"])
        if not creds.valid:
            try:
                creds.refresh(Request())
            except RefreshError as exc:
                if "invalid_grant" in str(exc):
                    raise ReauthRequiredError(
                        "Authorization expired or was revoked.",
                        next_step="Run yti auth login again.",
                    ) from exc
                raise UpstreamError("Google could not refresh the access token.") from exc
            except TransportError as exc:
                raise UpstreamError("Could not reach Google to refresh authorization.") from exc
            record["credentials"] = json.loads(creds.to_json())
            self.save(record)
        return str(creds.token)

    def logout(self) -> None:
        record = self.load()
        if not record:
            return
        credentials = record["credentials"]
        token = credentials.get("refresh_token") or credentials.get("token")
        revoked = False
        try:
            if token:
                response = httpx.post(
                    "https://oauth2.googleapis.com/revoke", data={"token": token}, timeout=10
                )
                revoked = response.status_code == 200
                if response.status_code == 400:
                    body = response.json()
                    revoked = isinstance(body, dict) and body.get("error") == "invalid_token"
        except (httpx.HTTPError, ValueError):
            revoked = False
        finally:
            self.forget()

        if not revoked:
            raise UpstreamError(
                "You are signed out locally, but Google revocation could not be confirmed.",
                next_step="Remove YTI-MCP's access in your Google Account connections.",
            )

    def forget(self) -> None:
        if self.load():
            try:
                keyring.delete_password(self.service, self.account)
            except KeyringError as exc:
                raise AuthRequiredError("Unable to delete the stored OAuth session.") from exc
