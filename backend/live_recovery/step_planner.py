"""Chooses the next step for a case, using the same strategy the tests measure."""

from __future__ import annotations

from backend.domain.actions import CHARGE_ACTIONS
from backend.domain.failure_classes import FailureClass
from backend.domain.failure_classification import classify
from backend.guardrails.planned_action import PlannedAction
from backend.ledger import event_types as ev
from backend.live_recovery.display_text import long_date
from backend.live_recovery.payment_case import CaseStatus, PaymentCase
from backend.live_recovery.plain_reasons import plain_reason_for
from backend.live_recovery.recovery_session import LAST_DAY, RecoverySession
from backend.live_recovery.recovery_tools import RecoveryTools

DAYS_TO_WAIT_FOR_CUSTOMER = 2


def set_next_step(session: RecoverySession, case: PaymentCase,
                  plan: PlannedAction, why: str) -> None:
    """Replaces whatever was planned before. There is never a second plan."""
    replaced = case.next_step
    case.next_step = plan
    case.wait_until_day = None
    case.status_note = why

    is_charge = plan.action in CHARGE_ACTIONS
    case.status = (CaseStatus.RETRY_PLANNED if is_charge
                   else CaseStatus.WAITING_FOR_CUSTOMER)

    case.trace.abandoned_on_day = None

    if plan.day <= session.day:
        return  # It runs right now, and that is what gets recorded.
    when = long_date(session.date_of(plan.day))
    title = f"{'Payment retry' if is_charge else 'Message'} planned for {when}"
    if replaced is not None and replaced.day != plan.day:
        why = f"{why} The earlier plan for {long_date(session.date_of(replaced.day))} was cancelled."
    session.log(case.payment.id, ev.NEXT_STEP, title, why)


def wait_for_customer(session: RecoverySession, case: PaymentCase, note: str) -> None:
    case.next_step = None
    case.wait_until_day = session.day + DAYS_TO_WAIT_FOR_CUSTOMER
    case.status = CaseStatus.WAITING_FOR_CUSTOMER
    case.status_note = note


def stop_case(session: RecoverySession, case: PaymentCase, note: str) -> None:
    case.stop(session.day, note)
    session.log(case.payment.id, ev.ABANDONED, "Stopped", note)


def _reason_for_stopping(case: PaymentCase) -> str:
    if classify(case.payment.reason_code).failure_class is FailureClass.INTENT_NEGATIVE:
        return "The customer cancelled this payment on purpose, so WinBack doesn't chase it."
    return "Everything sensible has been tried. More attempts would only annoy the customer."


def plan_next_step(session: RecoverySession, case: PaymentCase,
                   tools: RecoveryTools, earliest_day: int) -> None:
    plan = tools.strategy.plan(case.payment, case.customer, case.trace, session.day)
    if plan is None:
        stop_case(session, case, _reason_for_stopping(case))
        return

    plan.day = max(plan.day, earliest_day)
    if plan.day > LAST_DAY:
        stop_case(session, case, "The next useful day is after the 21-day limit.")
        return
    set_next_step(session, case, plan, plain_reason_for(case.payment.reason_code))
