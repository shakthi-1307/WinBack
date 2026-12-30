"""What happens when a customer replies: read it, decide, act.

The AI is used in the first step only. Everything after that is plain code.
"""

from __future__ import annotations

from backend.agents.reply_reader_agent import read_reply
from backend.customer_messages.message_purposes import MessagePurpose
from backend.customer_replies.reply_decisions import (
    DecisionKind,
    ReplyDecision,
    ReplySituation,
    decide_what_to_do,
)
from backend.customer_replies.reply_intents import ReplyIntent
from backend.domain.actions import CHARGE_ACTIONS, Action
from backend.guardrails.planned_action import PlannedAction
from backend.ledger import event_types as ev
from backend.live_recovery.case_messages import send_answer
from backend.live_recovery.payment_case import (
    CaseStatus,
    HoldReason,
    PaymentCase,
    ReplyRecord,
)
from backend.live_recovery.recovery_session import LAST_DAY, RecoverySession
from backend.live_recovery.recovery_tools import RecoveryTools
from backend.live_recovery.step_planner import set_next_step, stop_case, wait_for_customer
from backend.live_recovery.step_runner import run_step_if_due

HOLDS_ONLY_THE_OWNER_CAN_LIFT = {HoldReason.CANCELLATION, HoldReason.CLOSED_BY_OWNER}


def _pass_to_owner(session, case, tools, note: str, text: str) -> None:
    case.put_on_hold(case.hold_reason if case.hold_reason in HOLDS_ONLY_THE_OWNER_CAN_LIFT
                     else HoldReason.OWNER_REVIEW, note)
    session.log(case.payment.id, ev.ON_HOLD, "Waiting for you", note)
    send_answer(session, case, tools, MessagePurpose.PASSED_TO_OWNER, customer_text=text)


def _retry_on_day(session, case, tools, decision: ReplyDecision, text: str) -> None:
    case.release_hold()
    day = session.day_of(decision.on_date)
    plan = PlannedAction(Action.RETRY_SCHEDULED, day=day,
                         amount_paise=case.payment.amount_paise,
                         rationale=decision.explanation)
    verdict = tools.policy.check(plan, case.payment, case.customer, case.state)
    if not verdict.approved and verdict.rule != "COOLDOWN":
        session.log(case.payment.id, ev.BLOCKED, "A safety rule stopped a charge",
                    f"{verdict.rule}: {verdict.reason}")
        _pass_to_owner(session, case, tools, verdict.reason, text)
        return
    if not verdict.approved:
        plan.day += 1

    set_next_step(session, case, plan, decision.explanation)
    if plan.day > session.day:
        send_answer(session, case, tools, MessagePurpose.DATE_CONFIRMED, plan.day, text)
    run_step_if_due(session, case, tools)


def _remind_on_day(session, case, tools, decision: ReplyDecision, text: str) -> None:
    case.release_hold()
    day = session.day_of(decision.on_date)
    if day <= session.day:
        _send_link(session, case, tools, text)
        return
    set_next_step(session, case, PlannedAction(
        Action.REPROMPT, day=day, rationale=decision.explanation), decision.explanation)
    send_answer(session, case, tools, MessagePurpose.REMINDER_CONFIRMED, day, text)


def _send_link(session, case, tools, text: str) -> None:
    """The planned retry is dropped: a customer who is about to pay by link
    must not also be charged automatically."""
    case.release_hold()
    if send_answer(session, case, tools, MessagePurpose.LINK_SENT, customer_text=text):
        wait_for_customer(session, case, "A payment link was sent. Waiting for the customer.")
    else:
        case.put_on_hold(HoldReason.OWNER_REVIEW,
                         "The customer wants to pay another way but asked not to be messaged.")


def _stop_messaging(session, case) -> None:
    case.state.opted_out = True
    planned = case.next_step
    if case.is_finished or case.status is CaseStatus.NEEDS_OWNER:
        return
    if planned is not None and planned.action in CHARGE_ACTIONS:
        case.status_note = "The planned retry stays, but no more messages will be sent."
    else:
        stop_case(session, case, "The customer asked not to be messaged, so WinBack stopped.")


def _act(session: RecoverySession, case: PaymentCase, tools: RecoveryTools,
         decision: ReplyDecision, text: str) -> None:
    kind = decision.kind

    if kind is DecisionKind.STOP_MESSAGING:
        _stop_messaging(session, case)
    elif kind is DecisionKind.HOLD_FOR_CANCELLATION:
        case.put_on_hold(HoldReason.CANCELLATION, "The customer wants to cancel.")
        session.log(case.payment.id, ev.ON_HOLD, "Waiting for you", case.status_note)
        send_answer(session, case, tools, MessagePurpose.CANCELLATION_RECEIVED,
                    customer_text=text)
    elif kind is DecisionKind.HOLD_AND_CHECK_PAYMENT:
        case.put_on_hold(HoldReason.CHECK_PAYMENT,
                         "The customer says this is already paid. Please check.")
        session.log(case.payment.id, ev.ON_HOLD, "Waiting for you", case.status_note)
        send_answer(session, case, tools, MessagePurpose.CHECKING_PAYMENT, customer_text=text)
    elif kind is DecisionKind.PASS_TO_OWNER:
        _pass_to_owner(session, case, tools, decision.explanation, text)
    elif kind is DecisionKind.RETRY_ON_DAY:
        _retry_on_day(session, case, tools, decision, text)
    elif kind is DecisionKind.REMIND_ON_DAY:
        _remind_on_day(session, case, tools, decision, text)
    elif kind is DecisionKind.SEND_PAYMENT_LINK:
        _send_link(session, case, tools, text)
    elif kind is DecisionKind.KEEP_PLAN:
        case.unclear_replies = 0
        send_answer(session, case, tools, MessagePurpose.PLAN_KEPT, customer_text=text)
    else:
        case.unclear_replies += 1
        purpose = (MessagePurpose.ASK_FOR_DATE if kind is DecisionKind.ASK_FOR_DATE
                   else MessagePurpose.ASK_AGAIN)
        send_answer(session, case, tools, purpose, customer_text=text)


def handle_reply(session: RecoverySession, payment_id: str, customer_message_id: str,
                 text: str, tools: RecoveryTools) -> bool:
    """Returns False if this exact message was already handled."""
    session.require_running()
    case = session.case(payment_id)
    if session.has_seen_message(customer_message_id):
        return False

    session.add_message(payment_id, "customer", text,
                        customer_message_id=customer_message_id)
    reading = read_reply(text, session.today, tools.ai)

    if case.status is CaseStatus.PAID and reading.intent is not ReplyIntent.STOP_MESSAGES:
        decision = ReplyDecision(DecisionKind.PASS_TO_OWNER,
                                 "This payment is already done, so nothing changes.")
    else:
        decision = decide_what_to_do(reading, ReplySituation(
            today=session.today,
            last_allowed_date=session.date_of(LAST_DAY),
            can_be_charged=case.can_be_charged,
            already_asked_again=case.unclear_replies > 0,
            owner_must_decide=case.hold_reason in HOLDS_ONLY_THE_OWNER_CAN_LIFT,
        ))

    case.last_reply = ReplyRecord(
        text=text, intent=reading.intent.value,
        pay_on=reading.pay_on.isoformat() if reading.pay_on else None,
        confidence=reading.confidence, read_by=reading.read_by,
        looks_hostile=reading.looks_hostile, decision=decision.kind.value,
        explanation=decision.explanation)
    session.log(payment_id, ev.REPLY_RECEIVED, "Customer replied", decision.explanation)

    if case.status is CaseStatus.PAID:
        if decision.kind is DecisionKind.STOP_MESSAGING:
            case.state.opted_out = True
        else:
            send_answer(session, case, tools, MessagePurpose.PASSED_TO_OWNER, customer_text=text)
        return True

    _act(session, case, tools, decision, text)
    return True
