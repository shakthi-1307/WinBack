"""Every safety rule in plain words, for the dashboard.

The numbers come from Limits, so this page can never disagree with the code.
"""

from __future__ import annotations

from dataclasses import dataclass

from backend.guardrails.limits import Limits


@dataclass(frozen=True)
class RuleDescription:
    code: str
    title: str
    explanation: str


def describe_rules(limits: Limits) -> list[RuleDescription]:
    return [
        RuleDescription("AMOUNT_TAMPERED", "The amount can never change",
                        "It is fixed the moment the payment fails. Nobody can change it by chat, not even the AI."),
        RuleDescription("CHARGE_CAP", f"At most {limits.max_charge_attempts} charge attempts",
                        "After that, WinBack never charges this payment again by itself."),
        RuleDescription("COOLDOWN", "Only one charge a day",
                        "Trying many times in a row annoys customers and banks."),
        RuleDescription("CONTACT_CAP", f"At most {limits.max_contacts} messages",
                        "This counts messages WinBack starts. Answers to the customer don't count."),
        RuleDescription("QUIET_HOURS", "No messages at night",
                        f"Nothing is sent between {limits.quiet_hours_start % 12} pm and {limits.quiet_hours_end} am."),
        RuleDescription("DND", "Respect do-not-disturb",
                        "These customers get email only: no SMS, WhatsApp or calls."),
        RuleDescription("CUSTOMER_OPTED_OUT", "Stop means stop",
                        "If a customer asks for no more messages, they get none."),
        RuleDescription("PAYMENT_ON_HOLD", "Nothing happens while you're checking",
                        "A payment waiting for your decision is never charged."),
        RuleDescription("MANDATE_INVALID", "No charge without permission",
                        "If the customer's autopay permission has ended, their account isn't touched."),
        RuleDescription("WINDOW_EXPIRED", f"Give up after {limits.max_recovery_window_days} days",
                        "Chasing longer costs more than it brings back."),
    ]
