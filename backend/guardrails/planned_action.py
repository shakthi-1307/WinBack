"""A proposed action, and the verdict on it."""

from __future__ import annotations

from dataclasses import dataclass

from backend.domain.actions import Action
from backend.domain.payment_models import Channel


@dataclass
class PlannedAction:
    action: Action
    day: int
    """Days since the original failure."""
    hour: int = 10
    channel: Channel | None = None
    amount_paise: int = 0
    rationale: str = ""

    first_presented_day: int | None = None
    """Set when an attempt is repeated after a network failure: the day it was
    first sent. The idempotency key uses it, so the repeat has the SAME key and
    the gateway can recognise it instead of charging twice."""

    @property
    def key_day(self) -> int:
        return self.day if self.first_presented_day is None else self.first_presented_day


@dataclass
class Verdict:
    approved: bool
    rule: str = ""
    reason: str = ""
