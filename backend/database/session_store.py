"""Saves, loads and deletes recovery sessions."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

from backend.database.database_connection import create_tables, open_database
from backend.database.session_serializer import row_to_json, session_from_json, state_to_json
from backend.live_recovery.recovery_session import RecoverySession

KEEP_UNUSED_SESSIONS_FOR = timedelta(days=7)


def _now() -> str:
    return datetime.now(UTC).isoformat()


class SessionStore:
    def __init__(self, path: Path) -> None:
        self._path = path
        create_tables(path)

    def save(self, session: RecoverySession) -> None:
        """State, messages and events are written in one transaction. Message
        and event rows are only ever added, never changed."""
        with open_database(self._path) as db:
            db.execute(
                "INSERT INTO sessions (id, updated_at, state) VALUES (?, ?, ?) "
                "ON CONFLICT(id) DO UPDATE SET updated_at = excluded.updated_at, "
                "state = excluded.state",
                (session.id, _now(), state_to_json(session)))
            saved_messages = self._highest_number(db, "messages", session.id)
            db.executemany(
                "INSERT INTO messages (session_id, number, customer_message_id, content) "
                "VALUES (?, ?, ?, ?)",
                [(session.id, m.number, m.customer_message_id, row_to_json(m))
                 for m in session.messages if m.number > saved_messages])
            saved_events = self._highest_number(db, "session_events", session.id)
            db.executemany(
                "INSERT INTO session_events (session_id, number, content) VALUES (?, ?, ?)",
                [(session.id, e.number, row_to_json(e))
                 for e in session.events if e.number > saved_events])

    @staticmethod
    def _highest_number(db, table: str, session_id: str) -> int:
        # `table` is one of two names written above, never user input.
        row = db.execute(f"SELECT COALESCE(MAX(number), 0) FROM {table} WHERE session_id = ?",
                         (session_id,)).fetchone()
        return row[0]

    def load(self, session_id: str) -> RecoverySession | None:
        with open_database(self._path) as db:
            row = db.execute("SELECT state FROM sessions WHERE id = ?",
                             (session_id,)).fetchone()
            if row is None:
                return None
            messages = db.execute("SELECT content FROM messages WHERE session_id = ? "
                                  "ORDER BY number", (session_id,)).fetchall()
            events = db.execute("SELECT content FROM session_events WHERE session_id = ? "
                                "ORDER BY number", (session_id,)).fetchall()
        return session_from_json(session_id, row[0], [m[0] for m in messages],
                                 [e[0] for e in events])

    def replace(self, session: RecoverySession) -> None:
        """Used by "Start again": the old demo is removed first."""
        with open_database(self._path) as db:
            db.execute("DELETE FROM sessions WHERE id = ?", (session.id,))
        self.save(session)

    def delete_unused(self) -> int:
        cutoff = (datetime.now(UTC) - KEEP_UNUSED_SESSIONS_FOR).isoformat()
        with open_database(self._path) as db:
            return db.execute("DELETE FROM sessions WHERE updated_at < ?", (cutoff,)).rowcount
