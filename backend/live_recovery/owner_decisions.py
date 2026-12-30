"""The owner's three choices when WinBack hands a payment over."""

from __future__ import annotations

from enum import Enum

from backend.ledger import event_types as ev
from backend.live_recovery.payment_case import CaseStatus, HoldReason
from backend.live_recovery.recovery_session import RecoveryError, RecoverySession
from backend.live_recovery.recovery_tools import RecoveryTools
from backend.live_recovery.step_planner import plan_next_step, stop_case
from backend.live_recovery.step_runner import run_step_if_due


class OwnerChoice(str, Enum):
    MARK_PAID = "mark_paid"
    CONTINUE = "continue"
    CLOSE = "close"


def apply_owner_choice(session: RecoverySession, payment_id: str,
                       choice: OwnerChoice, tools: RecoveryTools) -> None:
    session.require_running()
    case = session.case(payment_id)
    if case.status is not CaseStatus.NEEDS_OWNER:
        raise RecoveryError("This payment isn't waiting for a decision.")

    if choice is OwnerChoice.MARK_PAID:
        case.mark_paid(session.day, "You confirmed this payment.")
        session.log(payment_id, ev.OWNER_DECISION, "You marked this as paid")
    elif choice is OwnerChoice.CLOSE:
        session.log(payment_id, ev.OWNER_DECISION, "You closed this payment")
        stop_case(session, case, "You closed this payment.")
        case.state.on_hold = True
        case.hold_reason = HoldReason.CLOSED_BY_OWNER
    else:
        case.release_hold()
        session.log(payment_id, ev.OWNER_DECISION, "You asked WinBack to continue")
        plan_next_step(session, case, tools, earliest_day=session.day)
        run_step_if_due(session, case, tools)
