"""No calls, SMS or WhatsApp to do-not-disturb customers."""

from __future__ import annotations

from backend.domain.actions import CONTACT_ACTIONS
from backend.guardrails.planned_action import Verdict


def dnd_registration_respected(plan, payment, customer, state, limits):
    if (plan.action in CONTACT_ACTIONS
            and customer.dnd
            and plan.channel in limits.dnd_blocked_channels):
        return Verdict(False, "DND",
                       f"Customer is DND-registered; {plan.channel} is not "
                       "permitted. Email remains available.")
    return None
