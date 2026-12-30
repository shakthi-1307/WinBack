"""Gives every visitor their own private demo, using a random cookie.

One request at a time per visitor: a double click on "Next day" waits for the
first click to finish, so it can never charge the same payment twice.
"""

from __future__ import annotations

import secrets
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta, timezone

from fastapi import Request, Response

from backend.api.app_services import recovery_tools, session_store
from backend.config.app_settings import app_settings
from backend.demo.demo_customers import create_demo_session
from backend.live_recovery.recovery_calendar import start_recovery
from backend.live_recovery.recovery_session import RecoverySession

COOKIE_NAME = "winback_visitor"
COOKIE_LIFETIME = timedelta(days=7)
INDIA = timezone(timedelta(hours=5, minutes=30))

_LOCKS = [threading.RLock() for _ in range(64)]


def _today_in_india() -> date:
    return datetime.now(UTC).astimezone(INDIA).date()


@contextmanager
def _one_at_a_time(visitor_id: str) -> Iterator[None]:
    with _LOCKS[hash(visitor_id) % len(_LOCKS)]:
        yield


def _set_cookie(response: Response, visitor_id: str) -> None:
    response.set_cookie(COOKIE_NAME, visitor_id, httponly=True, samesite="lax",
                        secure=app_settings().secure_cookies,
                        max_age=int(COOKIE_LIFETIME.total_seconds()))


def _new_session(visitor_id: str) -> RecoverySession:
    session = create_demo_session(visitor_id, _today_in_india())
    start_recovery(session, recovery_tools())
    session_store().replace(session)
    return session


@contextmanager
def visitor_session(request: Request, response: Response) -> Iterator[RecoverySession]:
    """Loads this visitor's demo and saves it afterwards. If the work inside
    fails, nothing is saved."""
    visitor_id = request.cookies.get(COOKIE_NAME, "")
    session = session_store().load(visitor_id) if visitor_id else None
    if session is None:
        # An unknown id is never adopted: the server always picks the id.
        visitor_id = secrets.token_urlsafe(24)
        session_store().delete_unused()
    _set_cookie(response, visitor_id)

    with _one_at_a_time(visitor_id):
        # Loaded again inside the lock: another request may have just finished.
        session = session_store().load(visitor_id) or _new_session(visitor_id)
        yield session
        session_store().save(session)


def start_again(request: Request, response: Response) -> RecoverySession:
    with visitor_session(request, response) as current:
        visitor_id = current.id
    with _one_at_a_time(visitor_id):
        return _new_session(visitor_id)
