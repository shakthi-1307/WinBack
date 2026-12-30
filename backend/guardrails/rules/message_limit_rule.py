"""A maximum number of outreach messages per payment."""

from __future__ import annotations

from backend.domain.actions import CONTACT_ACTIONS
from backend.guardrails.planned_action import Verdict


def contact_cap_not_exceeded(plan, payment, customer, state, limits):
    if plan.action in CONTACT_ACTIONS and state.contacts_used >= limits.max_contacts:
        return Verdict(False, "CONTACT_CAP",
                       f"Already sent {state.contacts_used} of "
                       f"{limits.max_contacts} permitted messages.")
    return None
