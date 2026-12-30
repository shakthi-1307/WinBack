"""Nothing happens to a payment that is on hold.

A payment goes on hold when the customer says they already paid, asks to
cancel, or when a person needs to look at it. Only the owner, or a new
instruction from the customer, takes it off hold.
"""

from __future__ import annotations

from backend.guardrails.planned_action import Verdict


def payment_must_not_be_on_hold(plan, payment, customer, state, limits):
    if state.on_hold:
        return Verdict(False, "PAYMENT_ON_HOLD",
                       "This payment is on hold until it has been checked.")
    return None
