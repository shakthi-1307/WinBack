"""A real model endpoint. OpenAI-compatible, so Groq works unchanged.

Failure policy
--------------
This client NEVER raises. A model provider returning 403, timing out, or
emitting malformed JSON is an operational event, not a reason to abandon a
recovery campaign — and in this system it is a survivable one, because the
lookup table already decides four fifths of every batch and the rule tier is
a complete strategy on its own.

So a failed call returns an empty payload, the validation layer substitutes
the conservative default, and the transaction is handled by rules. Losing the
model costs a percent or two of recovery, not the run.

After three consecutive failures the circuit opens and calls stop. A provider
that is down stays down for a while, and 400 doomed HTTP requests help nobody.
After a minute one call is let through to see whether it has recovered, so a
long-running server is not stuck without AI forever.
"""

from __future__ import annotations

import json
import os
import time
from typing import Any

from backend.config.env_file_loader import ensure_loaded
from backend.llm.client_interface import Usage
from backend.llm.retired_models import current_model

DEFAULT_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_MODEL = "openai/gpt-oss-120b"
"""The best reader of customer replies: see docs/reply_reading_results.md."""
TIMEOUT_SECONDS = 30
CIRCUIT_TRIPS_AFTER = 3
CIRCUIT_RETRY_AFTER_SECONDS = 60
USER_AGENT = "winback/1.0"
"""Sent on every request. Some providers sit behind a firewall that rejects
Python's default user agent with a 403 before the key is even looked at."""


class LiveClient:
    def __init__(self, model: str | None = None,
                 timeout_seconds: float = TIMEOUT_SECONDS) -> None:
        ensure_loaded()
        self.base_url = os.environ.get("WINBACK_BASE_URL") or DEFAULT_BASE_URL
        self.model = current_model(
            model or os.environ.get("WINBACK_MODEL") or DEFAULT_MODEL, self.base_url)
        self.api_key = os.environ["WINBACK_API_KEY"]
        self.usage = Usage()
        self.timeout_seconds = timeout_seconds
        self._circuit_opened_at = 0.0
        self.retry_after_seconds: float | None = None
        """How long the provider asked us to wait, after a rate limit."""

    # -- the one place a model failure is turned into a shrug ----------

    def _record_failure(self, message: str) -> dict[str, Any]:
        self.usage.failures += 1
        self.usage.consecutive_failures += 1
        self.usage.last_error = message[:500]
        if self.usage.consecutive_failures >= CIRCUIT_TRIPS_AFTER:
            self.usage.circuit_open = True
            self._circuit_opened_at = time.monotonic()
        return {}

    def _record_success(self) -> None:
        self.usage.consecutive_failures = 0
        self.usage.circuit_open = False

    def close_circuit(self) -> None:
        """For callers that do their own waiting between tries."""
        self.usage.consecutive_failures = 0
        self.usage.circuit_open = False

    def _circuit_blocks_call(self) -> bool:
        waited = time.monotonic() - self._circuit_opened_at
        return self.usage.circuit_open and waited < CIRCUIT_RETRY_AFTER_SECONDS

    def complete_json(self, system: str, user: str,
                      schema_keys: list[str]) -> dict[str, Any]:
        if self._circuit_blocks_call():
            return {}

        import urllib.error
        import urllib.request

        body = json.dumps({
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0,
        }).encode()

        request = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=body,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "User-Agent": USER_AGENT,
            },
        )

        self.usage.calls += 1
        self.retry_after_seconds = None

        try:
            with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                payload = json.loads(response.read())
        except urllib.error.HTTPError as error:
            # The body carries the provider's actual complaint — an expired
            # key, a decommissioned model, a rate limit. Keep it: a useless
            # error message costs more debugging time than the outage.
            detail = ""
            try:
                self.retry_after_seconds = float((error.headers or {}).get("retry-after"))
            except (TypeError, ValueError):
                pass  # not a rate limit, or no waiting time was given
            try:
                detail = json.loads(error.read() or b"{}").get("error", {}).get("message", "")
            except Exception:
                pass
            return self._record_failure(
                f"HTTP {error.code} from {self.base_url}: {detail or error.reason}"
            )
        except Exception as error:
            return self._record_failure(f"{type(error).__name__}: {error}")

        try:
            usage = payload.get("usage", {})
            self.usage.prompt_tokens += usage.get("prompt_tokens", 0)
            self.usage.completion_tokens += usage.get("completion_tokens", 0)
            content = payload["choices"][0]["message"]["content"]
            parsed = json.loads(content)
        except (AttributeError, KeyError, IndexError, TypeError,
                json.JSONDecodeError) as error:
            return self._record_failure(f"unusable response: {error}")

        self._record_success()
        return parsed if isinstance(parsed, dict) else {}
