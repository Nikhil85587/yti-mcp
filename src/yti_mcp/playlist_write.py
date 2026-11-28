"""FR-5.5–9: immutable proposals and a durable journal of confirmed writes."""

import json
import math
import secrets
import sqlite3
import time
from collections import Counter
from typing import cast

from yti_mcp.app import AppContext
from yti_mcp.errors import (
    ChannelRequiredError,
    InvalidInputError,
    NotFoundError,
    UpstreamError,
    YTIError,
)
from yti_mcp.models import PlaylistConstraints, Privacy, ToolResult
from yti_mcp.playlist_selection import choose
from yti_mcp.tools.common import UNTRUSTED_NOTE


def database(ctx: AppContext) -> sqlite3.Connection:
    if ctx.settings.provider == "fixture":
        if ctx.proposal_database is None:
            ctx.proposal_database = sqlite3.connect(
                ":memory:", isolation_level=None, check_same_thread=False
            )
        db = ctx.proposal_database
    else:
        ctx.settings.data_dir.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(ctx.settings.db_path, isolation_level=None)
    db.execute(
        "CREATE TABLE IF NOT EXISTS proposals (id TEXT PRIMARY KEY, expires REAL, payload TEXT, "
        "owner TEXT, playlist TEXT, added INTEGER DEFAULT 0, pending TEXT)"
    )
    db.execute(
        "CREATE TABLE IF NOT EXISTS playlist_audit (at REAL, proposal TEXT, confirmation TEXT)"
    )
    db.execute("DELETE FROM proposals WHERE expires <= ?", (time.time(),))
    return db


def propose(ctx: AppContext, c: PlaylistConstraints) -> ToolResult:
    selected = choose(ctx, c)
    rows = [
        {
            "id": v.id,
            "title": v.title,
            "url": v.url,
            "channel": v.channel_title,
            "channel_id": v.channel_id,
            "duration_seconds": v.duration_seconds,
            "relevance": score,
        }
        for v, score in selected
    ]
    relaxed = max(Counter(v.channel_id for v, _ in selected).values()) > math.ceil(len(rows) / 3)
    token = secrets.token_urlsafe(24)
    expires = time.time() + 900
    payload = {
        "proposal_id": token,
        "topic": c.topic,
        "privacy": c.privacy,
        "videos": rows,
        "total_seconds": sum(v.duration_seconds or 0 for v, _ in selected),
        "creation_units": 1 + 50 * (len(rows) + 1),
        "expires_at_unix": expires,
        "relaxed_constraints": ["channel cap"] if relaxed else [],
        "untrusted_note": UNTRUSTED_NOTE,
    }
    with ctx.proposal_lock:
        db = database(ctx)
        try:
            db.execute(
                "INSERT INTO proposals(id, expires, payload) VALUES(?,?,?)",
                (token, expires, json.dumps(payload)),
            )
        finally:
            if ctx.settings.provider != "fixture":
                db.close()
    return ToolResult(payload, "Review the exact list before approving creation.")


def create(ctx: AppContext, token: str, confirmation: str) -> ToolResult:
    if confirmation not in {"elicited", "client-reported"}:
        raise InvalidInputError("User approval is required.")
    with ctx.proposal_lock:
        db = database(ctx)
        try:
            return write(ctx, db, token, confirmation)
        finally:
            if ctx.settings.provider != "fixture":
                db.close()


def write(ctx: AppContext, db: sqlite3.Connection, token: str, confirmation: str) -> ToolResult:
    # Claim each network operation durably before issuing it. A concurrent caller
    # observes pending and cannot repeat a write after a crash or unknown outcome.
    row = db.execute(
        "SELECT payload, owner, playlist, added, pending FROM proposals WHERE id=? AND expires>?",
        (token, time.time()),
    ).fetchone()
    if not row:
        raise NotFoundError(
            "Unknown or expired proposal.", next_step="Build a fresh proposal and review it."
        )
    raw, owner, playlist, added, pending = row
    data = json.loads(raw)
    ids = [v["id"] for v in data["videos"]]
    if pending:
        raise UpstreamError(
            "A write is in progress or its outcome was uncertain.",
            next_step="Inspect the account before retrying.",
            details={"playlist_id": playlist, "added": ids[:added]},
        )
    calls = (
        ["channels.list"]
        + ([] if playlist else ["playlists.insert"])
        + ["playlistItems.insert"] * (len(ids) - added)
    )
    ctx.quota.preflight(calls, tool="create_playlist")
    me = ctx.provider.get_my_channel()
    if me is None:
        raise ChannelRequiredError("This account needs a YouTube channel.")
    if owner and owner != me.id:
        raise InvalidInputError("Sign in to the account that began this proposal.")
    db.execute("INSERT INTO playlist_audit VALUES(?,?,?)", (time.time(), token, confirmation))
    while not playlist or added < len(ids):
        op = "playlist" if not playlist else ids[added]
        claim = db.execute(
            "UPDATE proposals SET pending=?,owner=? WHERE id=? AND pending IS NULL AND added=? "
            "AND playlist IS ? AND (owner IS NULL OR owner=?) AND expires>?",
            (op, me.id, token, added, playlist, me.id, time.time()),
        )
        if claim.rowcount != 1:
            raise InvalidInputError(
                "Proposal changed, expired or is being written. Review its status."
            )
        try:
            if playlist is None:
                playlist = ctx.provider.insert_playlist(
                    data["topic"][:150], "", cast(Privacy, data["privacy"])
                )
            else:
                ctx.provider.insert_playlist_item(playlist, ids[added], added)
                added += 1
        except YTIError as exc:
            if not isinstance(exc, UpstreamError):
                db.execute("UPDATE proposals SET pending=NULL WHERE id=?", (token,))
            exc.details.update(
                {"playlist_id": playlist, "added": ids[:added], "remaining": ids[added:]}
            )
            raise
        db.execute(
            "UPDATE proposals SET playlist=?,added=?,pending=NULL WHERE id=?",
            (playlist, added, token),
        )
    return ToolResult(
        {"url": f"https://www.youtube.com/playlist?list={playlist}", "added": ids},
        "Playlist created.",
    )
