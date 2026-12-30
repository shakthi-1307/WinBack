"""No charge without a valid autopay permission (mandate)."""

from __future__ import annotations

from backend.domain.actions import CHARGE_ACTIONS
from backend.guardrails.planned_action import Verdict


def mandate_must_be_valid(plan, payment, customer, state, limits):
    if plan.action in CHARGE_ACTIONS and not payment.mandate_valid:
        return Verdict(False, "MANDATE_INVALID",
                       "The customer's payment permission has expired or been "
                       "revoked. No charge may be attempted at all.")
    return None
