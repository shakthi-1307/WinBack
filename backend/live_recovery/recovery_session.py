"""One visitor's shop: their customers, conversations and calendar day."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta

from backend.guardrails.limits import Limits
from backend.live_recovery.payment_case import PaymentCase

LAST_DAY = Limits().max_recovery_window_days


class RecoveryError(Exception):
    """An action that cannot be done right now. The text is safe to show."""


class UnknownPaymentError(Exception):
    """There is no payment with this id in the visitor's shop."""


@dataclass
class ChatMessage:
    number: int
    payment_id: str
    day: int
    sender: str
    """'winback' or 'customer'."""
    text: str
    channel: str = ""
    written_by: str = ""
    has_payment_link: bool = False
    customer_message_id: str | None = None
    """Sent by the browser with every reply, so a repeat is recognised."""


@dataclass
class SessionEvent:
    number: int
    payment_id: str
    day: int
    type: str
    title: str
    detail: str = ""


@dataclass
class RecoverySession:
    id: str
    start_date: date
    business_name: str
    cases: dict[str, PaymentCase]
    bank_works_from_day: dict[str, int | None]
    """The demo bank's own knowledge. No decision code may read this."""

    day: int = 0
    paused: bool = False
    messages: list[ChatMessage] = field(default_factory=list)
    events: list[SessionEvent] = field(default_factory=list)

    @property
    def today(self) -> date:
        return self.date_of(self.day)

    @property
    def is_over(self) -> bool:
        return self.day >= LAST_DAY

    def date_of(self, day: int) -> date:
        return self.start_date + timedelta(days=day)

    def day_of(self, when: date) -> int:
        return (when - self.start_date).days

    def case(self, payment_id: str) -> PaymentCase:
        if payment_id not in self.cases:
            raise UnknownPaymentError(payment_id)
        return self.cases[payment_id]

    def messages_for(self, payment_id: str) -> list[ChatMessage]:
        return [m for m in self.messages if m.payment_id == payment_id]

    def events_for(self, payment_id: str) -> list[SessionEvent]:
        return [e for e in self.events if e.payment_id == payment_id]

    def has_seen_message(self, customer_message_id: str) -> bool:
        return any(m.customer_message_id == customer_message_id for m in self.messages)

    def log(self, payment_id: str, type_: str, title: str, detail: str = "") -> None:
        self.events.append(SessionEvent(len(self.events) + 1, payment_id, self.day,
                                        type_, title, detail))

    def add_message(self, payment_id: str, sender: str, text: str, **extra) -> None:
        self.messages.append(ChatMessage(len(self.messages) + 1, payment_id,
                                         self.day, sender, text, **extra))

    def require_running(self) -> None:
        if self.paused:
            raise RecoveryError("WinBack is paused. Press Resume first.")
