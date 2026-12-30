"""A minimum gap between two charge attempts."""

from __future__ import annotations

from backend.domain.actions import CHARGE_ACTIONS
from backend.guardrails.planned_action import Verdict


def charge_cooldown_respected(plan, payment, customer, state, limits):
    if (plan.action in CHARGE_ACTIONS
            and state.last_charge_day is not None
            and plan.day - state.last_charge_day < limits.min_days_between_charges):
        return Verdict(False, "COOLDOWN",
                       f"Last charge was on day {state.last_charge_day}. "
                       f"Minimum gap is {limits.min_days_between_charges} day(s).")
    return None
