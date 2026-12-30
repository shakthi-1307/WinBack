"""Starting a shop's recovery, and moving it forward one day at a time."""

from __future__ import annotations

from backend.customer_messages.message_purposes import MessagePurpose
from backend.live_recovery.payment_case import CaseStatus
from backend.live_recovery.recovery_session import RecoveryError, RecoverySession
from backend.live_recovery.recovery_tools import RecoveryTools
from backend.live_recovery.step_planner import plan_next_step, stop_case
from backend.live_recovery.step_runner import run_step_if_due, tell_customer_about_retry


def start_recovery(session: RecoverySession, tools: RecoveryTools) -> None:
    for case in session.cases.values():
        plan_next_step(session, case, tools, earliest_day=0)
        if case.next_step is not None and case.next_step.day > session.day:
            tell_customer_about_retry(session, case, tools, MessagePurpose.RETRY_PLANNED)
        run_step_if_due(session, case, tools)


def go_to_next_day(session: RecoverySession, tools: RecoveryTools) -> None:
    session.require_running()
    if session.is_over:
        raise RecoveryError("The 21 days are over. Start again to try something else.")

    session.day += 1
    for case in session.cases.values():
        if case.is_finished or case.status is CaseStatus.NEEDS_OWNER:
            continue
        waited_long_enough = (case.wait_until_day is not None
                              and session.day >= case.wait_until_day)
        if case.next_step is None and waited_long_enough:
            plan_next_step(session, case, tools, earliest_day=session.day)
        run_step_if_due(session, case, tools)

        if session.is_over and not case.is_finished and case.status is not CaseStatus.NEEDS_OWNER:
            stop_case(session, case, "The 21-day limit was reached.")
