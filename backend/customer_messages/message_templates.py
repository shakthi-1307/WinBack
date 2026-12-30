"""The standard wording for every message.

Always available, so WinBack can still write to customers with no AI. The
words in {braces} are filled in by code, never by the AI.
"""

from __future__ import annotations

from backend.customer_messages.message_purposes import MessagePurpose as Purpose

TEMPLATES: dict[Purpose, str] = {
    Purpose.RETRY_PLANNED: (
        "Hi {name}, your {amount} payment to {business} didn't go through. "
        "We'll try again on {date}. If another day suits you better, just reply here."),
    Purpose.RETRY_FAILED: (
        "Hi {name}, we tried your {amount} payment again and it didn't go through. "
        "We'll try once more on {date}. Reply with another day if that's better for you."),
    Purpose.NEW_METHOD_NEEDED: (
        "Hi {name}, your {amount} payment to {business} didn't go through, and this "
        "payment method won't work again as it is. You can pay another way with the button below."),
    Purpose.FINISH_PAYMENT: (
        "Hi {name}, your {amount} payment to {business} wasn't completed. "
        "You can finish it with the button below."),
    Purpose.FOLLOW_UP: (
        "Hi {name}, a quick reminder: your {amount} payment to {business} is still open. "
        "You can pay with the button below, or reply if you need help."),
    Purpose.PROMISED_DAY_REMINDER: (
        "Hi {name}, here is the link you asked for today. "
        "You can pay {amount} to {business} with the button below."),
    Purpose.DATE_CONFIRMED: (
        "Thanks {name}. We'll try your {amount} payment on {date}. "
        "You don't need to do anything until then."),
    Purpose.REMINDER_CONFIRMED: (
        "Thanks {name}. We'll send you a payment link on {date}."),
    Purpose.PLAN_KEPT: "Great, thanks {name}. Nothing changes.",
    Purpose.LINK_SENT: (
        "Sure {name}. You can pay {amount} by UPI, card or net banking with the button below."),
    Purpose.CHECKING_PAYMENT: (
        "Thanks for telling us, {name}. We've paused everything while {business} checks your payment."),
    Purpose.CANCELLATION_RECEIVED: (
        "Understood, {name}. We won't charge you, and {business} will contact you about cancelling."),
    Purpose.ASK_FOR_DATE: (
        "No problem, {name}. Which date should we try the {amount} payment?"),
    Purpose.ASK_AGAIN: (
        "Sorry {name}, I didn't understand that. You can tell us a date to try again, "
        "ask for a payment link, or say that you want to cancel."),
    Purpose.PASSED_TO_OWNER: (
        "Thanks {name}. Someone from {business} will read this and get back to you."),
    Purpose.PAYMENT_RECEIVED: "We've received your {amount} payment. Thank you, {name}!",
}
