"""One failed payment that WinBack is working on, and where it stands."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from backend.domain.failure_classes import FailureClass
from backend.domain.failure_classification import classify
from backend.domain.payment_models import Customer, FailedPayment, Trace
from backend.guardrails.limits import AttemptState
from backend.guardrails.planned_action import PlannedAction


class CaseStatus(str, Enum):
    RETRY_PLANNED = "retry_planned"
    WAITING_FOR_CUSTOMER = "waiting_for_customer"
    NEEDS_OWNER = "needs_owner"
    PAID = "paid"
    STOPPED = "stopped"


class HoldReason(str, Enum):
    CHECK_PAYMENT = "check_payment"
    CANCELLATION = "cancellation"
    OWNER_REVIEW = "owner_review"
    CLOSED_BY_OWNER = "closed_by_owner"


CLASSES_WHERE_CHARGING_CAN_WORK = {
    FailureClass.TIMING,
    FailureClass.TRANSIENT_SYSTEM,
    FailureClass.AMBIGUOUS,
}


@dataclass
class ReplyRecord:
    """The customer's latest reply and what WinBack made of it."""

    text: str
    intent: str
    pay_on: str | None
    confidence: float
    read_by: str
    looks_hostile: bool
    decision: str
    explanation: str


@dataclass
class PaymentCase:
    payment: FailedPayment
    customer: Customer
    customer_name: str
    trace: Trace
    state: AttemptState
    status: CaseStatus = CaseStatus.RETRY_PLANNED
    status_note: str = ""

    next_step: PlannedAction | None = None
    """At most ONE step is ever planned. A new plan replaces the old one, so an
    old retry can never fire next to the new one and charge twice."""

    wait_until_day: int | None = None
    hold_reason: HoldReason | None = None
    unclear_replies: int = 0
    last_reply: ReplyRecord | None = None

    @property
    def is_finished(self) -> bool:
        return self.status in {CaseStatus.PAID, CaseStatus.STOPPED}

    @property
    def can_be_charged(self) -> bool:
        failure = classify(self.payment.reason_code).failure_class
        return self.payment.mandate_valid and failure in CLASSES_WHERE_CHARGING_CAN_WORK

    def put_on_hold(self, reason: HoldReason, note: str) -> None:
        self.state.on_hold = True
        self.hold_reason = reason
        self.next_step = None
        self.wait_until_day = None
        self.status = CaseStatus.NEEDS_OWNER
        self.status_note = note

    def release_hold(self) -> None:
        self.state.on_hold = False
        self.hold_reason = None
        self.unclear_replies = 0

    def mark_paid(self, day: int, note: str) -> None:
        self.trace.recovered = True
        self.trace.recovered_on_day = day
        self.release_hold()
        self.next_step = None
        self.wait_until_day = None
        self.status = CaseStatus.PAID
        self.status_note = note

    def stop(self, day: int, note: str) -> None:
        self.trace.abandoned_on_day = day
        self.trace.abandon_reason = note
        self.next_step = None
        self.wait_until_day = None
        self.status = CaseStatus.STOPPED
        self.status_note = note
