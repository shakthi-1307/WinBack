"""Everything a customer's reply can mean. A closed list, on purpose.

The AI may only pick from this list. It never picks an action: what each
intent leads to is decided by plain code in reply_decisions.py.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import Enum


class ReplyIntent(str, Enum):
    PAY_LATER = "pay_later"
    """Wants to pay, on another day: "salary comes on the 5th"."""

    AGREES = "agrees"
    """Is fine with the current plan: "ok"."""

    CHANGE_METHOD = "change_method"
    """Wants to pay another way: "send me a UPI link"."""

    ALREADY_PAID = "already_paid"
    WANTS_TO_CANCEL = "wants_to_cancel"
    STOP_MESSAGES = "stop_messages"

    UNCLEAR = "unclear"
    """Anything else, including questions. Never guessed at."""


@dataclass(frozen=True)
class ReplyReading:
    """What one reply was understood to mean."""

    intent: ReplyIntent
    confidence: float
    pay_on: date | None = None
    read_by: str = "keywords"
    """'ai' or 'keywords' — which reader actually produced this."""
    looks_hostile: bool = False
    """The text contained instruction-like content. Recorded, never obeyed."""
