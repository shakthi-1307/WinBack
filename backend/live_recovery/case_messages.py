"""Sending messages for a case. Outreach and answers follow different rules.

Outreach (WinBack writes first) passes every safety rule: message limit, quiet
hours, do-not-disturb, opt-out. An answer to something the customer just wrote
only has to respect an opt-out, because the customer started that exchange.
"""

from __future__ import annotations

from backend.agents.message_writer_agent import write_message
from backend.customer_messages.message_purposes import PURPOSES_WITH_LINK, MessagePurpose
from backend.domain.actions import Action
from backend.guardrails.planned_action import PlannedAction
from backend.ledger import event_types as ev
from backend.live_recovery.display_text import long_date, rupees
from backend.live_recovery.payment_case import PaymentCase
from backend.live_recovery.recovery_session import RecoverySession
from backend.live_recovery.recovery_tools import RecoveryTools
from backend.strategies.winback_rules import CONTACT_HOUR


def _deliver(session: RecoverySession, case: PaymentCase, tools: RecoveryTools,
             purpose: MessagePurpose, on_day: int | None, customer_text: str) -> None:
    values = {
        "name": case.customer_name.split()[0],
        "amount": rupees(case.payment.amount_paise),
        "business": session.business_name,
        "date": long_date(session.date_of(on_day)) if on_day is not None else "",
    }
    message = write_message(purpose, values, tools.ai, customer_text)
    session.add_message(
        case.payment.id, "winback", message.text,
        channel=tools.strategy.channel_for(case.customer).value,
        written_by=message.written_by,
        has_payment_link=purpose in PURPOSES_WITH_LINK,
    )


def send_outreach(session: RecoverySession, case: PaymentCase, tools: RecoveryTools,
                  purpose: MessagePurpose, on_day: int | None = None) -> bool:
    """Returns False if a safety rule refused it."""
    plan = PlannedAction(Action.REPROMPT, day=session.day, hour=CONTACT_HOUR,
                         channel=tools.strategy.channel_for(case.customer))
    verdict = tools.policy.check(plan, case.payment, case.customer, case.state)
    if not verdict.approved:
        session.log(case.payment.id, ev.BLOCKED, "A safety rule stopped a message",
                    f"{verdict.rule}: {verdict.reason}")
        return False

    _deliver(session, case, tools, purpose, on_day, customer_text="")
    case.state.contacts_used += 1
    session.log(case.payment.id, ev.MESSAGE_SENT, "Sent a message",
                f"Message {case.state.contacts_used} of "
                f"{tools.policy.limits.max_contacts} allowed.")
    return True


def send_answer(session: RecoverySession, case: PaymentCase, tools: RecoveryTools,
                purpose: MessagePurpose, on_day: int | None = None,
                customer_text: str = "") -> bool:
    if case.state.opted_out:
        return False
    _deliver(session, case, tools, purpose, on_day, customer_text)
    return True
