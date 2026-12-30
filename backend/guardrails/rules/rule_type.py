"""The shape every safety rule has: it objects with a Verdict, or returns None."""

from __future__ import annotations

from collections.abc import Callable

from backend.domain.payment_models import Customer, FailedPayment
from backend.guardrails.limits import AttemptState, Limits
from backend.guardrails.planned_action import PlannedAction, Verdict

Rule = Callable[[PlannedAction, FailedPayment, Customer, AttemptState, Limits],
                "Verdict | None"]
