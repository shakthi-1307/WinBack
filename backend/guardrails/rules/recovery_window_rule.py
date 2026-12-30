"""Stop chasing once the recovery window has passed."""

from __future__ import annotations

from backend.guardrails.planned_action import Verdict


def must_be_inside_recovery_window(plan, payment, customer, state, limits):
    if plan.day > limits.max_recovery_window_days:
        return Verdict(False, "WINDOW_EXPIRED",
                       f"Day {plan.day} is past the "
                       f"{limits.max_recovery_window_days}-day recovery window. "
                       "Continuing to chase costs more than it returns.")
    return None
