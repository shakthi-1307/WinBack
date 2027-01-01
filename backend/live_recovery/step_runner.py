"""Carries out the planned step when its day comes: a charge, or a message.

Every step passes the safety rules here, on the day it runs, even if it was
already allowed on the day it was planned.
"""

from __future__ import annotations

from backend.customer_messages.message_purposes import MessagePurpose
from backend.demo.demo_bank import demo_bank_for
from backend.domain.actions import CHARGE_ACTIONS, Action
from backend.domain.failure_classes import FailureClass
from backend.domain.failure_classification import classify
from backend.domain.payment_models import Attempt
from backend.guardrails.planned_action import PlannedAction
from backend.ledger import event_types as ev
from backend.live_recovery.case_messages import send_answer, send_outreach
from backend.live_recovery.payment_case import HoldReason, PaymentCase
from backend.live_recovery.recovery_session import LAST_DAY, RecoverySession
from backend.live_recovery.recovery_tools import RecoveryTools
from backend.live_recovery.step_planner import (
    plan_next_step,
    set_next_step,
    stop_case,
    wait_for_customer,
)
from backend.payments.payment_executor import ExecutionResult, Executor

PURPOSE_FOR_CONTACT = {
    Action.NUDGE_FIX_INSTRUMENT: MessagePurpose.NEW_METHOD_NEEDED,
    Action.OFFER_ALTERNATE_METHOD: MessagePurpose.NEW_METHOD_NEEDED,
    Action.REPROMPT: MessagePurpose.FINISH_PAYMENT,
}


def tell_customer_about_retry(session: RecoverySession, case: PaymentCase,
                              tools: RecoveryTools, purpose: MessagePurpose) -> None:
    """A bank outage is not the customer's problem, so it is handled silently."""
    if case.next_step is None or case.next_step.action not in CHARGE_ACTIONS:
        return
    if classify(case.payment.reason_code).failure_class is FailureClass.TRANSIENT_SYSTEM:
        return
    send_outreach(session, case, tools, purpose, on_day=case.next_step.day)


def _charge(session: RecoverySession, case: PaymentCase, plan: PlannedAction,
            tools: RecoveryTools) -> ExecutionResult:
    executor = Executor(
        gateway=tools.gateway,
        decide_outcome=demo_bank_for(session.bank_works_from_day[case.payment.id]),
    )
    return executor.execute(
        plan=plan, payment=case.payment, customer=case.customer,
        attempt_index=len(case.trace.attempts) + 1,
        failure_class=classify(case.payment.reason_code).failure_class.value,
        payday_aligned=False,
    )


def _repeat_tomorrow(session: RecoverySession, case: PaymentCase,
                     plan: PlannedAction, why: str) -> None:
    if session.day >= LAST_DAY:
        stop_case(session, case, "The 21-day limit was reached.")
        return
    set_next_step(session, case, PlannedAction(
        action=plan.action, day=session.day + 1, hour=plan.hour,
        channel=plan.channel, amount_paise=plan.amount_paise,
        rationale=plan.rationale, first_presented_day=plan.first_presented_day), why)


def _handle_refusal(session: RecoverySession, case: PaymentCase,
                    plan: PlannedAction, rule: str, reason: str) -> None:
    session.log(case.payment.id, ev.BLOCKED, "A safety rule stopped a charge",
                f"{rule}: {reason}")
    if rule == "COOLDOWN":
        _repeat_tomorrow(session, case, plan, "Only one charge a day is allowed.")
    else:
        case.put_on_hold(HoldReason.OWNER_REVIEW, reason)


def _run_charge(session: RecoverySession, case: PaymentCase, plan: PlannedAction,
                tools: RecoveryTools) -> None:
    if case.unclear_replies > 0:
        # The customer wrote something we didn't understand, and hasn't answered
        # our question. It may have been "I already paid", so a person looks first.
        note = "The customer's last reply wasn't clear, so please read it before charging."
        case.put_on_hold(HoldReason.OWNER_REVIEW, note)
        session.log(case.payment.id, ev.ON_HOLD, "Waiting for you", note)
        return

    verdict = tools.policy.check(plan, case.payment, case.customer, case.state)
    if not verdict.approved:
        _handle_refusal(session, case, plan, verdict.rule, verdict.reason)
        return

    result = _charge(session, case, plan, tools)
    if result.error:
        # We do not know whether the charge landed. The repeat carries the
        # original day, and so the same idempotency key.
        plan.first_presented_day = plan.key_day
        session.log(case.payment.id, ev.GATEWAY_ERROR, "Could not reach the payment gateway",
                    "The same attempt will be sent again tomorrow, with the same key.")
        _repeat_tomorrow(session, case, plan, "The payment gateway could not be reached.")
        return

    approved = result.recovered
    case.trace.attempts.append(Attempt(
        txn_id=case.payment.id, attempt_index=len(case.trace.attempts) + 1,
        day=session.day, action=plan.action.value, success=approved,
        probability=result.outcome.probability, is_charge=True,
        contacted_customer=False, reason=plan.rationale))
    case.state.charges_used += 1
    case.state.last_charge_day = session.day

    order = f"Order {result.gateway.order_id}."
    if approved:
        case.mark_paid(session.day, "The retry worked.")
        session.log(case.payment.id, ev.RECOVERED, "Payment received", order)
        send_answer(session, case, tools, MessagePurpose.PAYMENT_RECEIVED)
        return

    session.log(case.payment.id, ev.EXECUTED, "Tried the payment, the bank said no",
                f"{order} Attempt {case.state.charges_used} of "
                f"{tools.policy.limits.max_charge_attempts} allowed.")
    plan_next_step(session, case, tools, earliest_day=session.day + 1)
    tell_customer_about_retry(session, case, tools, MessagePurpose.RETRY_FAILED)


def _run_message(session: RecoverySession, case: PaymentCase, plan: PlannedAction,
                 tools: RecoveryTools) -> None:
    promised = case.last_reply is not None and case.last_reply.decision == "remind_on_day"
    if promised:
        purpose = MessagePurpose.PROMISED_DAY_REMINDER
    elif any(attempt.contacted_customer for attempt in case.trace.attempts):
        purpose = MessagePurpose.FOLLOW_UP
    else:
        purpose = PURPOSE_FOR_CONTACT[plan.action]
    if not send_outreach(session, case, tools, purpose):
        stop_case(session, case, "No more messages are allowed for this payment.")
        return

    case.trace.attempts.append(Attempt(
        txn_id=case.payment.id, attempt_index=len(case.trace.attempts) + 1,
        day=session.day, action=plan.action.value, success=False, probability=0.0,
        is_charge=False, contacted_customer=True, reason=plan.rationale))
    wait_for_customer(session, case, "A payment link was sent. Waiting for the customer.")


def run_step_if_due(session: RecoverySession, case: PaymentCase,
                    tools: RecoveryTools) -> None:
    plan = case.next_step
    if plan is None or plan.day > session.day:
        return
    case.next_step = None
    case.state.days_elapsed = session.day
    if plan.action in CHARGE_ACTIONS:
        _run_charge(session, case, plan, tools)
    else:
        _run_message(session, case, plan, tools)
