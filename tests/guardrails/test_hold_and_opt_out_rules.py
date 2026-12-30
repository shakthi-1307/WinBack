import pytest

from backend.domain.actions import Action
from backend.domain.payment_models import Channel, Customer, FailedPayment
from backend.guardrails.limits import AttemptState
from backend.guardrails.planned_action import PlannedAction
from backend.guardrails.policy_engine import PolicyEngine

CUSTOMER = Customer("c", payday=1, dnd=False, preferred_channel=Channel.EMAIL,
                    tenure_months=1, prior_failures=0)
PAYMENT = FailedPayment("t", "c", 100, "insufficient_funds", 1, True)
CHARGE = PlannedAction(Action.RETRY_SCHEDULED, day=1, amount_paise=100)
MESSAGE = PlannedAction(Action.REPROMPT, day=1, hour=11, channel=Channel.EMAIL)


def check(plan, **state):
    return PolicyEngine().check(plan, PAYMENT, CUSTOMER,
                                AttemptState(amount_paise_snapshot=100, **state))


@pytest.mark.parametrize("plan", [CHARGE, MESSAGE])
def test_nothing_happens_on_hold(plan):
    assert check(plan).approved
    assert check(plan, on_hold=True).rule == "PAYMENT_ON_HOLD"


def test_opting_out_blocks_messages_but_not_an_agreed_charge():
    assert check(MESSAGE, opted_out=True).rule == "CUSTOMER_OPTED_OUT"
    assert check(CHARGE, opted_out=True).approved
