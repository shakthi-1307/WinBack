"""Why WinBack chose its plan, in words anyone can follow."""

from __future__ import annotations

from backend.domain.failure_classes import FailureClass
from backend.domain.failure_classification import classify

PLAIN_REASONS = {
    FailureClass.TIMING:
        "There wasn't enough money that day. Trying right after payday works far more often.",
    FailureClass.TRANSIENT_SYSTEM:
        "The bank's system was down. That usually passes quickly, so it's worth trying again soon.",
    FailureClass.CUSTOMER_ACTION_REQUIRED:
        "This card can't work any more. Charging it again would fail every time, so ask the customer.",
    FailureClass.PRESENT_FRICTION:
        "The customer was about to pay when something got in the way. A quick link helps them finish.",
    FailureClass.RISK_BLOCKED:
        "The bank flagged this payment. Repeating it could hurt the business, so offer another way to pay.",
    FailureClass.INTENT_NEGATIVE:
        "The customer cancelled on purpose.",
    FailureClass.AMBIGUOUS:
        "The bank gave no reason, so this was chosen from the customer's payment history.",
}


def plain_reason_for(reason_code: str) -> str:
    return PLAIN_REASONS[classify(reason_code).failure_class]
