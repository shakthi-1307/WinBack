"""Asks an AI model about every reply, slowly enough for a free plan.

Every answer is saved at once, so a run that hits the daily limit continues
where it stopped the next day. A reply the AI did not answer is never filled
in from the keyword reader: that would credit the AI with someone else's work.
"""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Callable
from datetime import date
from pathlib import Path

from backend.agents.reply_reader_agent import SYSTEM_PROMPT, read_reply
from backend.customer_replies.keyword_reply_reader import asks_to_stop_messages
from backend.customer_replies.reply_intents import ReplyIntent
from backend.llm.live_client import LiveClient
from backend.reply_evaluation.reply_dataset import DATASET_TODAY, LabelledReply
from backend.reply_evaluation.reply_scoring import Answer

SECONDS_BETWEEN_CALLS = 7
"""Free plans allow about 10 calls a minute."""
LONGEST_WAIT_SECONDS = 120
TRIES_PER_REPLY = 3


class AINotAnswering(Exception):
    """The model stopped answering. Answers so far are saved."""


class SavedAnswers:
    """Answers on disk, tied to the exact model and prompt that gave them."""

    def __init__(self, path: Path, model: str) -> None:
        self._path = path
        self._version = hashlib.sha256(
            f"{model}|{SYSTEM_PROMPT}|{DATASET_TODAY}".encode()).hexdigest()[:16]
        self._all = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}

    def get(self, text: str) -> Answer | None:
        saved = self._all.get(self._version, {}).get(text)
        if saved is None:
            return None
        return Answer(ReplyIntent(saved["intent"]),
                      date.fromisoformat(saved["pay_on"]) if saved["pay_on"] else None)

    def put(self, text: str, answer: Answer) -> None:
        self._all.setdefault(self._version, {})[text] = {
            "intent": answer.intent.value,
            "pay_on": answer.pay_on.isoformat() if answer.pay_on else None}
        self._path.parent.mkdir(parents=True, exist_ok=True)
        unfinished = self._path.with_suffix(".tmp")
        unfinished.write_text(json.dumps(self._all, ensure_ascii=False, indent=1), encoding="utf-8")
        unfinished.replace(self._path)


def _ask(client: LiveClient, text: str, wait: Callable[[float], None]) -> Answer:
    for attempt in range(TRIES_PER_REPLY):
        reading = read_reply(text, DATASET_TODAY, client)
        if reading.read_by == "ai" or asks_to_stop_messages(text):
            return Answer(reading.intent, reading.pay_on)

        client.close_circuit()  # this loop does its own waiting
        pause = client.retry_after_seconds or 10 * (attempt + 1)
        if pause > LONGEST_WAIT_SECONDS or attempt == TRIES_PER_REPLY - 1:
            break
        wait(pause)
    raise AINotAnswering(client.usage.last_error or "The AI gave an empty answer.")


def collect_answers(client: LiveClient, replies: list[LabelledReply], saved: SavedAnswers,
                    on_progress: Callable[[int, int], None] = lambda done, total: None,
                    wait: Callable[[float], None] = time.sleep) -> list[Answer]:
    answers = []
    for number, reply in enumerate(replies, start=1):
        answer = saved.get(reply.text)
        if answer is None:
            calls_before = client.usage.calls
            answer = _ask(client, reply.text, wait)
            saved.put(reply.text, answer)
            if client.usage.calls > calls_before and number < len(replies):
                wait(SECONDS_BETWEEN_CALLS)
        answers.append(answer)
        on_progress(number, len(replies))
    return answers
