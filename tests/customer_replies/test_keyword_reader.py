from datetime import date

import pytest

from backend.customer_replies.keyword_reply_reader import read_reply_with_keywords
from backend.customer_replies.reply_date_parser import find_payment_date

TODAY = date(2026, 12, 31)  # a Thursday


@pytest.mark.parametrize("text, intent, pay_on", [
    ("salary comes on the 5th", "pay_later", date(2027, 1, 5)),
    ("salary 5th varum", "pay_later", date(2027, 1, 5)),
    ("5 tareekh ko", "pay_later", date(2027, 1, 5)),
    ("nalaiku pay panren", "pay_later", date(2027, 1, 1)),
    ("in 3 days", "pay_later", date(2027, 1, 3)),
    ("after 2 weeks", "pay_later", date(2027, 1, 14)),
    ("Jan 7", "pay_later", date(2027, 1, 7)),
    ("don't cancel, I will pay on monday", "pay_later", date(2027, 1, 4)),
    ("try again now", "pay_later", TODAY),
    ("I don't have money now", "pay_later", None),
    ("no money today", "pay_later", None),
    ("will pay next friday", "pay_later", None),
    ("ok da", "agrees", None),
    ("already paid da", "already_paid", None),
    ("I paid on 5th", "already_paid", None),
    ("cancel my subscription", "wants_to_cancel", None),
    ("stop my subscription", "wants_to_cancel", None),
    ("STOP", "stop_messages", None),
    ("Don’t message me", "stop_messages", None),
    ("send upi link", "change_method", None),
    ("why did you charge me on 5th", "unclear", None),
    ("don't charge me on 5th", "unclear", None),
    ("I haven't paid yet", "unclear", None),
    ("asdf", "unclear", None),
])
def test_common_replies(text, intent, pay_on):
    reading = read_reply_with_keywords(text, TODAY)
    assert (reading.intent.value, reading.pay_on) == (intent, pay_on)


def test_a_day_the_month_does_not_have_moves_to_one_that_does():
    assert find_payment_date("on 31st", date(2027, 2, 10)) == date(2027, 3, 31)


@pytest.mark.parametrize("text", ["32nd", "31 feb", "99/99", "0th"])
def test_impossible_dates_are_ignored(text):
    assert find_payment_date(text, TODAY) is None
