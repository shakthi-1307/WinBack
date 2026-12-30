"""The full list of safety rules, in the order they run.

Order matters: the most absolute checks run first, so the reported reason is
the most fundamental one. Adding a rule means adding one file and one line here.
"""

from __future__ import annotations

from backend.guardrails.rules.amount_rule import amount_must_match_snapshot
from backend.guardrails.rules.charge_gap_rule import charge_cooldown_respected
from backend.guardrails.rules.charge_limit_rule import charge_cap_not_exceeded
from backend.guardrails.rules.customer_opt_out_rule import customer_must_not_have_opted_out
from backend.guardrails.rules.do_not_disturb_rule import dnd_registration_respected
from backend.guardrails.rules.mandate_rule import mandate_must_be_valid
from backend.guardrails.rules.message_limit_rule import contact_cap_not_exceeded
from backend.guardrails.rules.payment_on_hold_rule import payment_must_not_be_on_hold
from backend.guardrails.rules.quiet_hours_rule import outside_quiet_hours
from backend.guardrails.rules.recovery_window_rule import must_be_inside_recovery_window
from backend.guardrails.rules.rule_type import Rule

ALL_RULES: list[Rule] = [
    payment_must_not_be_on_hold,
    mandate_must_be_valid,
    amount_must_match_snapshot,
    must_be_inside_recovery_window,
    customer_must_not_have_opted_out,
    charge_cap_not_exceeded,
    contact_cap_not_exceeded,
    charge_cooldown_respected,
    dnd_registration_respected,
    outside_quiet_hours,
]
