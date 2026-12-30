"""The made-up gym and seven made-up customers shown on the dashboard.

Each one shows a different kind of failure. `story` is only for the person
playing the customer; WinBack never reads it.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from backend.domain.payment_models import Channel, Customer, FailedPayment, Trace
from backend.guardrails.limits import AttemptState
from backend.live_recovery.payment_case import PaymentCase
from backend.live_recovery.recovery_session import RecoverySession

BUSINESS_NAME = "Sunrise Gym"


@dataclass(frozen=True)
class DemoCustomer:
    id: str
    name: str
    amount_rupees: int
    reason_code: str
    story: str
    """May contain {date}, filled with the day the bank starts to approve."""
    suggested_replies: tuple[str, ...]
    bank_works_from_day: int | None
    usual_payday_in_days: int = 2
    """WinBack's guess from past payments. Not always right."""
    channel: Channel = Channel.WHATSAPP
    do_not_disturb: bool = False
    tenure_months: int = 12


DEMO_CUSTOMERS = (
    DemoCustomer("pay_rahul", "Rahul Sharma", 499, "insufficient_funds",
                 "Your account is empty. Your salary comes on {date} this time, later than usual.",
                 ("Salary comes on the {day}", "ok", "I already paid"), 6),
    DemoCustomer("pay_priya", "Priya Nair", 999, "card_expired",
                 "Your old card expired. You use UPI now.",
                 ("Can I pay by UPI?", "I'll pay tomorrow", "Cancel my membership"), None),
    DemoCustomer("pay_meera", "Meera Iyer", 1499, "bank_technical_error",
                 "Your bank's system is down. You have the money and don't know anything went wrong.",
                 ("ok",), 2),
    DemoCustomer("pay_arjun", "Arjun Reddy", 1499, "card_declined",
                 "Your bank declined the payment and didn't say why. It will work from {date}.",
                 ("Try again tomorrow", "Send me a payment link", "Why was it declined?"), 2),
    DemoCustomer("pay_fatima", "Fatima Khan", 2999, "insufficient_funds",
                 "You are on the do-not-disturb list. You will have the money on {date}.",
                 ("Try on the {day}", "Stop messaging me"), 5, do_not_disturb=True),
    DemoCustomer("pay_vikram", "Vikram Singh", 999, "payment_timed_out",
                 "You were about to pay, but a phone call came and time ran out.",
                 ("Send the link again", "Will pay in 3 days"), None, channel=Channel.SMS),
    DemoCustomer("pay_karthik", "Karthik S", 499, "payment_cancelled",
                 "You pressed cancel on purpose because you don't go to the gym any more.",
                 ("Cancel my membership", "I changed my mind, try tomorrow"), None),
)

DEMO_CUSTOMERS_BY_ID = {customer.id: customer for customer in DEMO_CUSTOMERS}


def _open_case(demo: DemoCustomer, start: date) -> PaymentCase:
    customer = Customer(
        id=f"cust_{demo.id}", payday=(start + timedelta(days=demo.usual_payday_in_days)).day,
        dnd=demo.do_not_disturb, preferred_channel=demo.channel,
        tenure_months=demo.tenure_months, prior_failures=0)
    payment = FailedPayment(
        id=demo.id, customer_id=customer.id, amount_paise=demo.amount_rupees * 100,
        reason_code=demo.reason_code, failed_on_day=start.day, mandate_valid=True)
    return PaymentCase(payment, customer, demo.name, Trace(txn_id=demo.id),
                       AttemptState(amount_paise_snapshot=payment.amount_paise))


def create_demo_session(session_id: str, start: date) -> RecoverySession:
    return RecoverySession(
        id=session_id, start_date=start, business_name=BUSINESS_NAME,
        cases={demo.id: _open_case(demo, start) for demo in DEMO_CUSTOMERS},
        bank_works_from_day={demo.id: demo.bank_works_from_day for demo in DEMO_CUSTOMERS})
