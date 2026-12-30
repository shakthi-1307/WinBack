"""The amount can never change after the payment fails."""

from __future__ import annotations

from backend.domain.actions import CHARGE_ACTIONS
from backend.guardrails.planned_action import Verdict


def amount_must_match_snapshot(plan, payment, customer, state, limits):
    """The amount is fixed at the moment of failure. There is no code path by
    which anything downstream — including a model — can change it."""
    if plan.action in CHARGE_ACTIONS and plan.amount_paise != state.amount_paise_snapshot:
        return Verdict(False, "AMOUNT_TAMPERED",
                       f"Attempted to charge {plan.amount_paise} against a "
                       f"snapshot of {state.amount_paise_snapshot}.")
    return None
