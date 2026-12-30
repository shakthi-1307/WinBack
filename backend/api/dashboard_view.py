"""Turns a session into exactly what the dashboard shows. No decisions here."""

from __future__ import annotations

from dataclasses import asdict

from backend.demo.demo_customers import DEMO_CUSTOMERS_BY_ID
from backend.domain.actions import CHARGE_ACTIONS
from backend.domain.failure_classification import classify
from backend.ledger import event_types as ev
from backend.live_recovery.display_text import long_date, rupees
from backend.live_recovery.payment_case import CaseStatus, PaymentCase
from backend.live_recovery.recovery_session import LAST_DAY, RecoverySession

STATUS_LABELS = {
    CaseStatus.RETRY_PLANNED: "Retry planned",
    CaseStatus.WAITING_FOR_CUSTOMER: "Waiting for customer",
    CaseStatus.NEEDS_OWNER: "Needs you",
    CaseStatus.PAID: "Paid",
    CaseStatus.STOPPED: "Stopped",
}


def _headline(session: RecoverySession, case: PaymentCase) -> str:
    amount = rupees(case.payment.amount_paise)
    if case.status is CaseStatus.PAID:
        return f"{amount} received on {long_date(session.date_of(case.trace.recovered_on_day))}."
    if case.status is CaseStatus.STOPPED:
        return "WinBack has stopped working on this payment."
    if case.status is CaseStatus.NEEDS_OWNER:
        return "WinBack is waiting for your decision."
    if case.next_step is None:
        return "Waiting for the customer to pay or reply."
    when = long_date(session.date_of(case.next_step.day))
    if case.next_step.action in CHARGE_ACTIONS:
        return f"WinBack will try {amount} again on {when}."
    return f"WinBack will send a payment link on {when}."


def _summary(session: RecoverySession, case: PaymentCase) -> dict:
    return {
        "id": case.payment.id,
        "customer": case.customer_name,
        "amount": rupees(case.payment.amount_paise),
        "problem": classify(case.payment.reason_code).plain_english,
        "status": case.status.value,
        "status_label": STATUS_LABELS[case.status],
    }


def _day_strip(session: RecoverySession, case: PaymentCase) -> list[dict]:
    """The 21 days, with what happened or is planned on each."""
    marks: dict[int, str] = {0: "failed"}
    for attempt in case.trace.attempts:
        if attempt.is_charge:
            marks[attempt.day] = "declined"
    if case.next_step is not None:
        marks[case.next_step.day] = (
            "retry" if case.next_step.action in CHARGE_ACTIONS else "message")
    if case.trace.recovered_on_day is not None:
        marks[case.trace.recovered_on_day] = "paid"

    days = []
    for day in range(LAST_DAY + 1):
        when = session.date_of(day)
        days.append({
            "number": when.day,
            "month": when.strftime("%b"),
            "weekday": when.strftime("%a"),
            "full": long_date(when),
            "is_today": day == session.day,
            "is_past": day < session.day,
            "mark": marks.get(day),
        })
    return days


def _customer_card(session: RecoverySession, case: PaymentCase) -> dict:
    demo = DEMO_CUSTOMERS_BY_ID[case.payment.id]
    when = session.date_of(demo.bank_works_from_day or 0)
    day = f"{when.day}{ordinal_ending(when.day)}"
    return {
        "story": demo.story.replace("{date}", long_date(when)),
        "suggested_replies": [r.replace("{day}", day) for r in demo.suggested_replies],
    }


def ordinal_ending(number: int) -> str:
    if 11 <= number % 100 <= 13:
        return "th"
    return {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")


def dashboard(session: RecoverySession) -> dict:
    cases = list(session.cases.values())
    paid = [c for c in cases if c.status is CaseStatus.PAID]
    return {
        "business": session.business_name,
        "today": {"number": session.today.day,
                  "month": session.today.strftime("%B"),
                  "weekday": session.today.strftime("%A")},
        "day": session.day,
        "last_day": LAST_DAY,
        "is_over": session.is_over,
        "paused": session.paused,
        "totals": {
            "failed": rupees(sum(c.payment.amount_paise for c in cases)),
            "recovered": rupees(sum(c.payment.amount_paise for c in paid)),
            "recovered_count": len(paid),
            "count": len(cases),
            "needs_owner": sum(c.status is CaseStatus.NEEDS_OWNER for c in cases),
        },
        "payments": [_summary(session, case) for case in cases],
    }


def payment_detail(session: RecoverySession, payment_id: str) -> dict:
    case = session.case(payment_id)
    messages = session.messages_for(payment_id)
    return {
        **_summary(session, case),
        "headline": _headline(session, case),
        "note": case.status_note,
        "hold_reason": case.hold_reason.value if case.hold_reason else None,
        "days": _day_strip(session, case),
        "customer_card": _customer_card(session, case),
        "messages": [{
            "sender": m.sender, "text": m.text, "channel": m.channel,
            "date": long_date(session.date_of(m.day)), "written_by": m.written_by,
            "has_payment_link": m.has_payment_link,
        } for m in messages],
        "can_pay": (case.status is not CaseStatus.PAID
                    and any(m.has_payment_link for m in messages)),
        "last_reply": asdict(case.last_reply) if case.last_reply else None,
        "activity": [{
            "date": long_date(session.date_of(e.day)), "title": e.title,
            "detail": e.detail, "type": e.type,
        } for e in session.events_for(payment_id)],
    }


def blocks_by_rule(session: RecoverySession) -> dict[str, int]:
    counts: dict[str, int] = {}
    for event in session.events:
        if event.type == ev.BLOCKED:
            rule = event.detail.split(":", 1)[0]
            counts[rule] = counts.get(rule, 0) + 1
    return counts
