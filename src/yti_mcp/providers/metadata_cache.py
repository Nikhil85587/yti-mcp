"""Short-lived public YouTube metadata in the local working database (NFR-8)."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Callable, Sequence
from contextlib import closing
from pathlib import Path
from time import time

from yti_mcp.models import ApiItem

CACHE_TTL_SECONDS = 24 * 60 * 60


class MetadataCache:
    def __init__(self, path: Path, *, clock: Callable[[], float] = time) -> None:
        self._path = path
        self._clock = clock
        path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as db, db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute(
                "CREATE TABLE IF NOT EXISTS public_metadata_cache ("
                "kind TEXT NOT NULL, id TEXT NOT NULL, fetched_at REAL NOT NULL, "
                "payload TEXT NOT NULL, PRIMARY KEY(kind, id))"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS public_metadata_cache_age "
                "ON public_metadata_cache(fetched_at)"
            )
        self.prune()

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self._path)
        db.execute("PRAGMA secure_delete=ON")
        return db

    def _prune(self, db: sqlite3.Connection) -> int:
        now = self._clock()
        return db.execute(
            "DELETE FROM public_metadata_cache WHERE fetched_at <= ? OR fetched_at > ?",
            (now - CACHE_TTL_SECONDS, now),
        ).rowcount

    def prune(self) -> int:
        with closing(self._connect()) as db, db:
            return self._prune(db)

    def get(self, kind: str, ids: Sequence[str]) -> dict[str, ApiItem]:
        placeholders = ",".join("?" for _ in ids)
        with closing(self._connect()) as db, db:
            self._prune(db)
            # Only the placeholder count changes. Kind and IDs are bound parameters.
            rows = db.execute(
                f"SELECT id, payload FROM public_metadata_cache WHERE kind=? "  # noqa: S608
                f"AND id IN ({placeholders})",
                (kind, *ids),
            )
            return {item_id: json.loads(payload) for item_id, payload in rows}

    def put(self, kind: str, items: dict[str, ApiItem]) -> None:
        now = self._clock()
        with closing(self._connect()) as db, db:
            db.executemany(
                "INSERT INTO public_metadata_cache (kind, id, fetched_at, payload) "
                "VALUES (?,?,?,?) "
                "ON CONFLICT (kind, id) DO UPDATE SET "
                "fetched_at=excluded.fetched_at, payload=excluded.payload "
                "WHERE excluded.fetched_at >= public_metadata_cache.fetched_at",
                [(kind, item_id, now, json.dumps(item)) for item_id, item in items.items()],
            )
