"""Opens the SQLite database and creates its tables."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

TABLES = """
CREATE TABLE IF NOT EXISTS sessions (
    id          TEXT PRIMARY KEY,
    updated_at  TEXT NOT NULL,
    state       TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS messages (
    session_id           TEXT    NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    number               INTEGER NOT NULL,
    customer_message_id  TEXT,
    content              TEXT    NOT NULL,
    PRIMARY KEY (session_id, number),
    UNIQUE (session_id, customer_message_id)
);
CREATE TABLE IF NOT EXISTS session_events (
    session_id  TEXT    NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    number      INTEGER NOT NULL,
    content     TEXT    NOT NULL,
    PRIMARY KEY (session_id, number)
);
CREATE INDEX IF NOT EXISTS idx_sessions_updated ON sessions(updated_at);
"""


def create_tables(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open_database(path) as connection:
        connection.executescript(TABLES)


@contextmanager
def open_database(path: Path) -> Iterator[sqlite3.Connection]:
    """One connection per use. Everything inside is saved together, or not at all."""
    connection = sqlite3.connect(path, timeout=10)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        with connection:
            yield connection
    finally:
        connection.close()
