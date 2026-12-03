"""Developer CLI (SRS §3.1): ``yti serve | quota | purge | auth``."""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

from yti_mcp import __version__
from yti_mcp.config import Settings
from yti_mcp.errors import InvalidInputError, YTIError
from yti_mcp.providers.metadata_cache import MetadataCache
from yti_mcp.quota import QuotaLedger, QuotaManager


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="yti", description="YouTube Video Intelligence MCP")
    parser.add_argument("--version", action="version", version=f"yti-mcp {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("serve", help="start the MCP server over stdio")
    sub.add_parser("quota", help="show today's live-API quota usage from the ledger")
    sub.add_parser("cache-prune", help="delete expired public metadata from the working database")
    purge = sub.add_parser(
        "purge", help="delete local cache, proposals and tokens (the quota ledger is kept)"
    )
    purge.add_argument("--yes", action="store_true", help="do not ask for confirmation")
    auth = sub.add_parser("auth", help="sign in, sign out, or show sign-in status (FR-6)")
    auth.add_argument("action", choices=["login", "logout", "status"])

    auth.add_argument(
        "--manage", action="store_true", help="complete a pending playlist scope upgrade"
    )
    args = parser.parse_args(argv)
    try:
        return _dispatch(args)
    except YTIError as exc:
        print(f"Error: {exc.message}\n{exc.next_step}", file=sys.stderr)
        return 1


def _dispatch(args: argparse.Namespace) -> int:
    if args.command == "serve":
        from yti_mcp.server import run

        run()
        return 0

    settings = Settings.from_env()
    if args.command == "quota":
        return _quota(settings)
    if args.command == "purge":
        return _purge(settings, assume_yes=args.yes)
    if args.command == "cache-prune":
        try:
            if settings.db_path.is_file():
                MetadataCache(settings.db_path)
        except sqlite3.Error:
            print(
                "Could not prune the public metadata cache. Check local storage.", file=sys.stderr
            )
            return 1
        print("Expired public metadata pruned.")
        return 0

    from yti_mcp.app import build_context
    from yti_mcp.oauth import OAuth
    from yti_mcp.tools.planned import auth_status

    oauth = OAuth(settings.data_dir)
    if args.action == "status":
        result = auth_status(build_context(settings))
        print(json.dumps(result, indent=2))
        return 0 if result["ok"] else 1
    if args.manage and args.action != "login":
        raise InvalidInputError("--manage is only valid for login.")
    if args.action == "login":
        oauth.login(args.manage)
    else:
        oauth.logout()
    print("Signed in." if args.action == "login" else "Signed out.")
    return 0


def _quota(settings: Settings) -> int:
    """Always read the persistent ledger, whatever YTI_PROVIDER says in this shell:
    the server usually runs with its own environment from the MCP client's config."""
    path = settings.ledger_path
    ledger = QuotaLedger(path if path.exists() else ":memory:")
    try:
        manager = QuotaManager(
            ledger, daily_share=settings.daily_share, playlist_reserve=settings.playlist_reserve
        )
        status = manager.status()
    finally:
        ledger.close()
    status.pop("exhausted_at_google", None)  # only known inside a running server
    print(json.dumps({"ledger": str(path), **status}, indent=2))
    return 0


def _purge(settings: Settings, *, assume_yes: bool) -> int:
    """Delete only files YTI-MCP owns (SRS §6.2.2), never the whole data directory:
    YTI_DATA_DIR might point somewhere that holds other files."""
    db = settings.db_path
    targets = [p for p in (db, _suffixed(db, "-wal"), _suffixed(db, "-shm")) if p.exists()]
    from yti_mcp.oauth import OAuth

    oauth = OAuth(settings.data_dir)
    has_token = oauth.load() is not None
    if not targets and not has_token:
        print("Nothing to delete: no local cache or proposals found.")
        return 0
    if not assume_yes:
        listing = "\n".join(f"  {p}" for p in targets)
        if has_token:
            listing += "\n  Stored OAuth session (OS keyring)"
        answer = input(f"Delete these files? This cannot be undone.\n{listing}\n[y/N] ")
        if answer.strip().lower() not in {"y", "yes"}:
            print("Cancelled.")
            return 1
    try:
        if has_token:
            oauth.forget()
        for path in targets:
            path.unlink()
    except OSError as exc:
        print(
            f"Could not delete {exc.filename}: {exc.strerror}. "
            "Stop any running `yti serve` (close your MCP client) and try again.",
            file=sys.stderr,
        )
        return 1
    print(f"Deleted {len(targets)} file(s). The quota ledger was kept.")
    return 0


def _suffixed(path: Path, suffix: str) -> Path:
    return path.with_name(path.name + suffix)


if __name__ == "__main__":
    raise SystemExit(main())
