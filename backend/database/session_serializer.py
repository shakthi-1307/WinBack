"""Turns a recovery session into JSON and back. No SQL here."""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import date
from typing import Any

from backend.domain.actions import Action
from backend.domain.payment_models import Attempt, Channel, Customer, FailedPayment, Trace
from backend.guardrails.limits import AttemptState
from backend.guardrails.planned_action import PlannedAction
from backend.live_recovery.payment_case import (
    CaseStatus,
    HoldReason,
    PaymentCase,
    ReplyRecord,
)
from backend.live_recovery.recovery_session import (
    ChatMessage,
    RecoverySession,
    SessionEvent,
)


def _plan_from(data: dict[str, Any] | None) -> PlannedAction | None:
    if data is None:
        return None
    channel = Channel(data["channel"]) if data["channel"] else None
    return PlannedAction(**{**data, "action": Action(data["action"]), "channel": channel})


def _case_from(data: dict[str, Any]) -> PaymentCase:
    customer = data["customer"]
    trace = data["trace"]
    return PaymentCase(
        payment=FailedPayment(**data["payment"]),
        customer=Customer(**{**customer,
                             "preferred_channel": Channel(customer["preferred_channel"])}),
        customer_name=data["customer_name"],
        trace=Trace(**{**trace, "attempts": [Attempt(**a) for a in trace["attempts"]]}),
        state=AttemptState(**data["state"]),
        status=CaseStatus(data["status"]),
        status_note=data["status_note"],
        next_step=_plan_from(data["next_step"]),
        wait_until_day=data["wait_until_day"],
        hold_reason=HoldReason(data["hold_reason"]) if data["hold_reason"] else None,
        unclear_replies=data["unclear_replies"],
        last_reply=ReplyRecord(**data["last_reply"]) if data["last_reply"] else None,
    )


def state_to_json(session: RecoverySession) -> str:
    """Messages and events are left out: each has its own table row."""
    return json.dumps({
        "start_date": session.start_date.isoformat(),
        "business_name": session.business_name,
        "day": session.day,
        "paused": session.paused,
        "bank_works_from_day": session.bank_works_from_day,
        "cases": {key: asdict(case) for key, case in session.cases.items()},
    })


def session_from_json(session_id: str, state: str, messages: list[str],
                      events: list[str]) -> RecoverySession:
    data = json.loads(state)
    return RecoverySession(
        id=session_id,
        start_date=date.fromisoformat(data["start_date"]),
        business_name=data["business_name"],
        cases={key: _case_from(case) for key, case in data["cases"].items()},
        bank_works_from_day=data["bank_works_from_day"],
        day=data["day"],
        paused=data["paused"],
        messages=[ChatMessage(**json.loads(row)) for row in messages],
        events=[SessionEvent(**json.loads(row)) for row in events],
    )


def row_to_json(row: ChatMessage | SessionEvent) -> str:
    return json.dumps(asdict(row), ensure_ascii=False)
