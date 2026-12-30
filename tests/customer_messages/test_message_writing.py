import pytest

from backend.agents.message_writer_agent import write_message
from backend.customer_messages.message_checks import is_safe_wording
from backend.customer_messages.message_purposes import MessagePurpose
from backend.customer_messages.message_templates import TEMPLATES
from tests.fake_ai import FakeAI

VALUES = {"name": "Rahul", "amount": "₹499", "date": "Tuesday, 5 January", "business": "Gym"}
PURPOSE = MessagePurpose.DATE_CONFIRMED


def test_every_purpose_has_a_template_that_fills_completely():
    for purpose in MessagePurpose:
        text = write_message(purpose, VALUES).text
        assert "{" not in text and "}" not in text


def test_good_ai_wording_is_used_and_code_fills_the_facts():
    ai = FakeAI({"message": "Sari {name}! {date} annaiku {amount} try panrom."})
    message = write_message(PURPOSE, VALUES, ai, "5th varum")
    assert message.text == "Sari Rahul! Tuesday, 5 January annaiku ₹499 try panrom."
    assert message.written_by == "ai"


@pytest.mark.parametrize("wording", [
    "", "We'll try ₹1 on {date}, {amount}", "Pay {amount} on {date} at www.evil.com",
    "{amount} on {date}, and you get a discount", "Thanks {name}", "{amount} {date} {secret}",
    "{amount.__class__} {date} {amount}", "{amount} on {date} or the 9th", "{amount} {date} " + "a" * 400,
])
def test_unsafe_ai_wording_is_replaced_by_the_template(wording):
    assert not is_safe_wording(wording, TEMPLATES[PURPOSE])
    message = write_message(PURPOSE, VALUES, FakeAI({"message": wording}), "ok")
    assert message.written_by == "template"


def test_text_that_is_not_text_is_survived():
    assert write_message(PURPOSE, VALUES, FakeAI({"message": 5}), "ok").written_by == "template"
