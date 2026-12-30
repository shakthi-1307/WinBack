"""A daily cap on AI calls, so a public demo cannot use up the API quota.

Over the cap it returns an empty answer, exactly like an outage, and WinBack
carries on with keywords and templates. The count is kept in memory, so it
restarts from zero when the server does.
"""

from __future__ import annotations

import threading
from datetime import date
from typing import Any

from backend.llm.client_interface import LLMClient, Usage


class DailyLimitedClient:
    def __init__(self, client: LLMClient, calls_per_day: int) -> None:
        self._client = client
        self._calls_per_day = calls_per_day
        self._day = date.today()
        self._used = 0
        self._lock = threading.Lock()

    @property
    def usage(self) -> Usage:
        return self._client.usage

    def _take_one(self) -> bool:
        with self._lock:
            if date.today() != self._day:
                self._day, self._used = date.today(), 0
            if self._used >= self._calls_per_day:
                return False
            self._used += 1
            return True

    def complete_json(self, system: str, user: str,
                      schema_keys: list[str]) -> dict[str, Any]:
        if not self._take_one():
            return {}
        return self._client.complete_json(system, user, schema_keys)
