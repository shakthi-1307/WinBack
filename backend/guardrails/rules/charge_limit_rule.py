"""A maximum number of charge attempts per payment."""

from __future__ import annotations

from backend.domain.actions import CHARGE_ACTIONS
from backend.guardrails.planned_action import Verdict


def charge_cap_not_exceeded(plan, payment, customer, state, limits):
    if plan.action in CHARGE_ACTIONS and state.charges_used >= limits.max_charge_attempts:
        return Verdict(False, "CHARGE_CAP",
                       f"Already used {state.charges_used} of "
                       f"{limits.max_charge_attempts} permitted charge attempts.")
    return None
