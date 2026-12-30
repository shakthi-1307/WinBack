"""The customer pays through the link themselves."""

from __future__ import annotations

import hashlib

from backend.customer_messages.message_purposes import MessagePurpose
from backend.ledger import event_types as ev
from backend.live_recovery.case_messages import send_answer
from backend.live_recovery.payment_case import CaseStatus
from backend.live_recovery.recovery_session import RecoveryError, RecoverySession
from backend.live_recovery.recovery_tools import RecoveryTools
from backend.payments.gateways.gateway_interface import GatewayError


def pay_through_link(session: RecoverySession, payment_id: str,
                     tools: RecoveryTools) -> None:
    session.require_running()
    case = session.case(payment_id)
    if case.status is CaseStatus.PAID:
        raise RecoveryError("This payment is already done.")
    if not any(m.has_payment_link for m in session.messages_for(payment_id)):
        raise RecoveryError("No payment link has been sent for this payment.")

    # One link per payment, so one key per payment: paying twice is impossible.
    key = "wb_link_" + hashlib.sha256(f"{session.id}|{payment_id}".encode()).hexdigest()[:24]
    try:
        result = tools.gateway.create_and_attempt(
            idempotency_key=key, amount_paise=case.payment.amount_paise,
            txn_id=payment_id, notes={"source": "payment_link"})
    except GatewayError as error:
        raise RecoveryError("The payment gateway could not be reached. "
                            "Nothing was charged. Please try again.") from error

    case.mark_paid(session.day, "The customer paid with the link.")
    session.log(payment_id, ev.RECOVERED, "Payment received",
                f"The customer paid with the link. Order {result.order_id}.")
    send_answer(session, case, tools, MessagePurpose.PAYMENT_RECEIVED)
