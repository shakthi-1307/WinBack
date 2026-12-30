"""What each kind of reply leads to. Plain code, no AI.

Read it as a table: intent in, decision out. The decision still has to pass
the safety rules before anything is charged or sent.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import Enum

from backend.customer_replies.reply_intents import ReplyIntent, ReplyReading


class DecisionKind(str, Enum):
    KEEP_PLAN = "keep_plan"
    RETRY_ON_DAY = "retry_on_day"
    REMIND_ON_DAY = "remind_on_day"
    SEND_PAYMENT_LINK = "send_payment_link"
    HOLD_AND_CHECK_PAYMENT = "hold_and_check_payment"
    HOLD_FOR_CANCELLATION = "hold_for_cancellation"
    STOP_MESSAGING = "stop_messaging"
    ASK_FOR_DATE = "ask_for_date"
    ASK_AGAIN = "ask_again"
    PASS_TO_OWNER = "pass_to_owner"


@dataclass(frozen=True)
class ReplySituation:
    """The facts a decision may depend on."""

    today: date
    last_allowed_date: date
    can_be_charged: bool
    """False when charging cannot work, such as an expired card."""
    already_asked_again: bool
    owner_must_decide: bool


@dataclass(frozen=True)
class ReplyDecision:
    kind: DecisionKind
    explanation: str
    on_date: date | None = None


def _unclear(situation: ReplySituation, kind: DecisionKind, why: str) -> ReplyDecision:
    if situation.already_asked_again:
        return ReplyDecision(DecisionKind.PASS_TO_OWNER,
                             "Two replies in a row were unclear, so a person should look.")
    return ReplyDecision(kind, why)


def _pay_later(reading: ReplyReading, situation: ReplySituation) -> ReplyDecision:
    if reading.pay_on is None:
        return _unclear(situation, DecisionKind.ASK_FOR_DATE,
                        "The customer wants to pay later but gave no date.")
    if reading.pay_on < situation.today:
        return _unclear(situation, DecisionKind.ASK_FOR_DATE,
                        "The date in the reply is already over.")
    if reading.pay_on > situation.last_allowed_date:
        return ReplyDecision(DecisionKind.PASS_TO_OWNER,
                             "The date is after the 21-day limit, so the owner decides.")
    if situation.can_be_charged:
        return ReplyDecision(DecisionKind.RETRY_ON_DAY,
                             "Try the payment on the day the customer chose.",
                             reading.pay_on)
    return ReplyDecision(DecisionKind.REMIND_ON_DAY,
                         "Charging this card cannot work, so send a payment link that day.",
                         reading.pay_on)


def decide_what_to_do(reading: ReplyReading, situation: ReplySituation) -> ReplyDecision:
    intent = reading.intent

    if intent is ReplyIntent.STOP_MESSAGES:
        return ReplyDecision(DecisionKind.STOP_MESSAGING,
                             "The customer asked for no more messages.")
    if intent is ReplyIntent.WANTS_TO_CANCEL:
        return ReplyDecision(DecisionKind.HOLD_FOR_CANCELLATION,
                             "Stop charging and tell the owner.")
    if situation.owner_must_decide:
        return ReplyDecision(DecisionKind.PASS_TO_OWNER,
                             "The owner is already handling this one.")
    if intent is ReplyIntent.ALREADY_PAID:
        return ReplyDecision(DecisionKind.HOLD_AND_CHECK_PAYMENT,
                             "Pause everything until someone checks the payment.")
    if intent is ReplyIntent.CHANGE_METHOD:
        return ReplyDecision(DecisionKind.SEND_PAYMENT_LINK,
                             "Send a link so the customer can pay another way.")
    if intent is ReplyIntent.AGREES:
        return ReplyDecision(DecisionKind.KEEP_PLAN, "The customer agrees, so nothing changes.")
    if intent is ReplyIntent.PAY_LATER:
        return _pay_later(reading, situation)
    return _unclear(situation, DecisionKind.ASK_AGAIN,
                    "The reply was not clear, so ask once more.")
