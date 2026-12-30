"""No outreach at night."""

from __future__ import annotations

from backend.domain.actions import CONTACT_ACTIONS
from backend.guardrails.planned_action import Verdict


def outside_quiet_hours(plan, payment, customer, state, limits):
    if plan.action in CONTACT_ACTIONS and (
        plan.hour >= limits.quiet_hours_start or plan.hour < limits.quiet_hours_end
    ):
        return Verdict(False, "QUIET_HOURS",
                       f"Hour {plan.hour:02d}:00 falls inside quiet hours "
                       f"({limits.quiet_hours_start}:00-{limits.quiet_hours_end}:00).")
    return None
