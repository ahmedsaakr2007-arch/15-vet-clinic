"""Data tier: the SQLite connection and small query helpers used by the logic tier."""

from __future__ import annotations

import os
import sqlite3
import sys
from typing import Any, Iterable

try:  # the hosted demo talks to Turso; the desktop build never has it
    import store  # type: ignore
except Exception:  # pragma: no cover - frozen build without store.py
    store = None


def remote_database() -> bool:
    """True when the app is talking to the shared Turso database, not a local file.

    Set TURSO_DATABASE_URL and TURSO_AUTH_TOKEN and every query goes over HTTPS to
    one database that all serverless instances share. Unset, nothing changes: a
    local SQLite file, the same code path the desktop build has always used.
    """
    return store is not None and store.enabled()

if getattr(sys, "frozen", False):
    # Packaged exe (PyInstaller): read bundled files from its temp folder,
    # keep the database next to the exe so it survives restarts.
    _RESOURCE_DIR = getattr(sys, "_MEIPASS")
    _RUN_DIR = os.path.dirname(sys.executable)
else:
    _RESOURCE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    _RUN_DIR = _RESOURCE_DIR

BASE_DIR = _RESOURCE_DIR
SCHEMA_PATH = os.path.join(_RESOURCE_DIR, "data", "schema.sql")
DEFAULT_DB = os.environ.get("APP_DB") or os.path.join(_RUN_DIR, "pawscare.db")


class Database:
    def __init__(self, path: str | None = None):
        self.path = path or DEFAULT_DB
        self._conn: sqlite3.Connection | None = None

    def connect(self) -> sqlite3.Connection:
        if self._conn is None:
            if remote_database():
                # Hosted demo: one Turso database, reached over HTTPS with a
                # server-side token. Same SQL, same call sites.
                self._conn = store.connect()  # type: ignore[assignment]
            else:
                self._conn = sqlite3.connect(self.path, check_same_thread=False)
                self._conn.row_factory = sqlite3.Row
                self._conn.execute("PRAGMA foreign_keys = ON")
        return self._conn

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def init_schema(self) -> None:
        if remote_database():
            # The schema file starts with DROP TABLE. On the shared database that
            # would wipe every visitor's record, so it is never run against one.
            raise RuntimeError(
                "Refusing to rebuild the schema of the shared database; "
                "load a local file with tools/turso_load.py instead")
        with open(SCHEMA_PATH, encoding="utf-8") as fh:
            self.connect().executescript(fh.read())
        self.connect().commit()

    def reset(self) -> None:
        """Drop and recreate every table (used by the seed script and tests)."""
        self.init_schema()

    # ------------------------------------------------------------ helpers
    def rows(self, sql: str, args: Iterable[Any] = ()) -> list[dict[str, Any]]:
        return [dict(r) for r in self.connect().execute(sql, tuple(args)).fetchall()]

    def row(self, sql: str, args: Iterable[Any] = ()) -> dict[str, Any] | None:
        r = self.connect().execute(sql, tuple(args)).fetchone()
        return dict(r) if r is not None else None

    def value(self, sql: str, args: Iterable[Any] = (), default: Any = 0) -> Any:
        r = self.connect().execute(sql, tuple(args)).fetchone()
        return default if r is None or r[0] is None else r[0]

    def run(self, sql: str, args: Iterable[Any] = ()) -> int:
        cur = self.connect().execute(sql, tuple(args))
        self.connect().commit()
        return int(cur.lastrowid or 0)

    def insert(self, table: str, values: dict[str, Any]) -> int:
        cols = ", ".join(values)
        marks = ", ".join("?" for _ in values)
        return self.run(f"INSERT INTO {table} ({cols}) VALUES ({marks})", list(values.values()))

    def update(self, table: str, row_id: Any, values: dict[str, Any], key: str = "id") -> None:
        if not values:
            return
        sets = ", ".join(f"{c} = ?" for c in values)
        self.run(f"UPDATE {table} SET {sets} WHERE {key} = ?", [*values.values(), row_id])
