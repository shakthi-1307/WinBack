"""Stand-in AI clients for tests."""

from __future__ import annotations

from typing import Any

from backend.llm.client_interface import Usage


class FakeAI:
    """Gives the prepared answers in order, then repeats the last one."""

    def __init__(self, *answers: dict[str, Any]) -> None:
        self.answers = list(answers)
        self.prompts: list[str] = []
        self.usage = Usage()

    def complete_json(self, system: str, user: str, schema_keys: list[str]) -> dict[str, Any]:
        self.prompts.append(user)
        return self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
