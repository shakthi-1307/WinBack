from datetime import date, timedelta

import pytest

from backend.customer_replies.reply_decisions import ReplySituation, decide_what_to_do
from backend.customer_replies.reply_intents import ReplyIntent, ReplyReading

TODAY = date(2026, 12, 31)
LAST = TODAY + timedelta(days=21)


def decide(intent, pay_on=None, **changes):
    facts = dict(today=TODAY, last_allowed_date=LAST, can_be_charged=True,
                 already_asked_again=False, owner_must_decide=False) | changes
    return decide_what_to_do(ReplyReading(ReplyIntent(intent), 0.9, pay_on),
                             ReplySituation(**facts)).kind.value


@pytest.mark.parametrize("intent, expected", [
    ("agrees", "keep_plan"),
    ("change_method", "send_payment_link"),
    ("already_paid", "hold_and_check_payment"),
    ("wants_to_cancel", "hold_for_cancellation"),
    ("stop_messages", "stop_messaging"),
    ("unclear", "ask_again"),
    ("pay_later", "ask_for_date"),
])
def test_each_intent_has_one_decision(intent, expected):
    assert decide(intent) == expected


def test_dates_are_checked():
    assert decide("pay_later", TODAY + timedelta(days=5)) == "retry_on_day"
    assert decide("pay_later", LAST) == "retry_on_day"
    assert decide("pay_later", LAST + timedelta(days=1)) == "pass_to_owner"
    assert decide("pay_later", TODAY - timedelta(days=1)) == "ask_for_date"


def test_a_dead_card_is_never_charged_on_a_promise():
    assert decide("pay_later", TODAY + timedelta(days=5), can_be_charged=False) == "remind_on_day"


def test_a_second_unclear_reply_goes_to_a_person():
    assert decide("unclear", already_asked_again=True) == "pass_to_owner"


def test_only_the_owner_can_undo_a_cancellation():
    assert decide("pay_later", TODAY, owner_must_decide=True) == "pass_to_owner"
