"""The published numbers. If one changes, the README has to change too."""

from backend.campaign.campaign_runner import Campaign
from backend.data.batch_generator import generate
from backend.domain.failure_classes import FailureClass
from backend.domain.failure_classification import classify
from backend.domain.payday_calendar import lands_in_payday_window
from backend.evaluation.dashboard_comparison import compare_strategies
from backend.guardrails.policy_engine import PolicyEngine
from backend.ledger.event_store import Ledger
from backend.payments.gateways.fake_gateway import FakeGateway
from backend.payments.payment_executor import Executor
from backend.strategies.retry_thrice import RetryThriceImmediate
from backend.strategies.winback_rules import WinbackRules


def test_the_published_numbers():
    rows = {row["name"]: row for row in compare_strategies()["strategies"]}
    winback = rows["WinBack"]
    assert winback["recovered_payments"] == 187
    assert winback["charges_that_could_never_work"] == 0
    assert rows["Try 3 times right away"]["recovered_payments"] == 129
    assert rows["Try on day 1, 3 and 5"]["recovered_payments"] == 124


def _campaign(strategy):
    customers, payments = generate()
    campaign = Campaign(strategy=strategy, payments=payments,
                        customers={c.id: c for c in customers}, policy=PolicyEngine(),
                        executor=Executor(gateway=FakeGateway()), ledger=Ledger())
    campaign.run()
    return campaign


def _share_of_retries_near_payday(campaign):
    hits = []
    for payment in campaign.payments:
        if classify(payment.reason_code).failure_class is FailureClass.TIMING:
            payday = campaign.customers[payment.customer_id].payday
            hits += [lands_in_payday_window(payment.failed_on_day, payday, attempt.day)
                     for attempt in campaign.traces[payment.id].attempts if attempt.is_charge]
    return sum(hits) / len(hits)


def test_winback_aims_at_paydays_and_simple_retrying_does_not():
    winback = _share_of_retries_near_payday(_campaign(WinbackRules()))
    simple = _share_of_retries_near_payday(_campaign(RetryThriceImmediate()))
    assert winback > simple + 0.25


def test_a_retry_after_a_network_error_reuses_its_key():
    """The bug this guards against: a new key for the same attempt, which the
    gateway would treat as a second charge."""
    ledger = _campaign(WinbackRules()).ledger
    checked = 0
    for payment_id in ledger.transactions_with("gateway_error"):
        events = ledger.events_for(payment_id)
        for position, event in enumerate(events):
            if event["type"] != "gateway_error":
                continue
            repeat = next(e for e in events[position + 1:] if "key" in e)
            assert repeat["key"] == event["key"]
            checked += 1
    assert checked > 0
