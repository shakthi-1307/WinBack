"""Why a message is being sent, and whether WinBack started the conversation."""

from __future__ import annotations

from enum import Enum


class MessagePurpose(str, Enum):
    # WinBack starts these, so every outreach rule applies to them.
    RETRY_PLANNED = "retry_planned"
    RETRY_FAILED = "retry_failed"
    NEW_METHOD_NEEDED = "new_method_needed"
    FINISH_PAYMENT = "finish_payment"
    FOLLOW_UP = "follow_up"
    PROMISED_DAY_REMINDER = "promised_day_reminder"

    # These answer the customer, or confirm something they did.
    DATE_CONFIRMED = "date_confirmed"
    REMINDER_CONFIRMED = "reminder_confirmed"
    PLAN_KEPT = "plan_kept"
    LINK_SENT = "link_sent"
    CHECKING_PAYMENT = "checking_payment"
    CANCELLATION_RECEIVED = "cancellation_received"
    ASK_FOR_DATE = "ask_for_date"
    ASK_AGAIN = "ask_again"
    PASSED_TO_OWNER = "passed_to_owner"
    PAYMENT_RECEIVED = "payment_received"


PURPOSES_WITH_LINK = frozenset({
    MessagePurpose.NEW_METHOD_NEEDED,
    MessagePurpose.FINISH_PAYMENT,
    MessagePurpose.FOLLOW_UP,
    MessagePurpose.PROMISED_DAY_REMINDER,
    MessagePurpose.LINK_SENT,
})
"""Messages of these kinds carry the payment button."""
