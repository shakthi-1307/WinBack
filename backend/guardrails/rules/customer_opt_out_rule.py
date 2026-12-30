"""A customer who asked for no more messages gets no more messages."""

from __future__ import annotations

from backend.domain.actions import CONTACT_ACTIONS
from backend.guardrails.planned_action import Verdict


def customer_must_not_have_opted_out(plan, payment, customer, state, limits):
    if plan.action in CONTACT_ACTIONS and state.opted_out:
        return Verdict(False, "CUSTOMER_OPTED_OUT",
                       "The customer asked not to be messaged again.")
    return None
