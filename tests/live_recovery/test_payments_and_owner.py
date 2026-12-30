from datetime import date, timedelta

import pytest

from backend.live_recovery.customer_payment import pay_through_link
from backend.live_recovery.display_text import rupees
from backend.live_recovery.owner_decisions import OwnerChoice, apply_owner_choice
from backend.live_recovery.recovery_session import RecoveryError
from tests.live_recovery.shop import Shop


def test_a_lost_connection_repeats_the_same_attempt_with_the_same_key():
    shop = Shop()
    shop.next_days()
    shop.gateway.offline = True
    shop.next_days()
    shop.gateway.offline = False
    assert shop.case("arjun").trace.attempts == []
    first_rahul = shop.charges_for("rahul")
    shop.next_days()
    keys = [key for _, key, _ in shop.charges_for("rahul")]
    assert len(first_rahul) == 1 and len(keys) == 2
    assert keys[0] == keys[1]


def test_paying_by_link_works_once():
    shop = Shop()
    pay_through_link(shop.session, "pay_priya", shop.tools)
    assert shop.case("priya").status.value == "paid"
    with pytest.raises(RecoveryError):
        pay_through_link(shop.session, "pay_priya", shop.tools)
    assert len(shop.charges_for("priya")) == 1


def test_no_link_no_payment():
    shop = Shop()
    with pytest.raises(RecoveryError):
        pay_through_link(shop.session, "pay_meera", shop.tools)


def test_a_failed_link_payment_changes_nothing():
    shop = Shop()
    shop.gateway.offline = True
    with pytest.raises(RecoveryError):
        pay_through_link(shop.session, "pay_priya", shop.tools)
    assert shop.case("priya").status.value == "waiting_for_customer"


@pytest.mark.parametrize("choice, status", [
    ("mark_paid", "paid"), ("close", "stopped"), ("continue", "retry_planned")])
def test_owner_choices(choice, status):
    shop = Shop()
    shop.reply("rahul", "already paid")
    apply_owner_choice(shop.session, "pay_rahul", OwnerChoice(choice), shop.tools)
    assert shop.case("rahul").status.value == status


def test_a_closed_payment_stays_closed():
    shop = Shop()
    shop.reply("rahul", "already paid")
    apply_owner_choice(shop.session, "pay_rahul", OwnerChoice.CLOSE, shop.tools)
    shop.reply("rahul", "try tomorrow")
    shop.next_days(5)
    assert shop.charges_for("rahul") == []


def test_the_owner_is_only_asked_when_needed():
    shop = Shop()
    with pytest.raises(RecoveryError):
        apply_owner_choice(shop.session, "pay_rahul", OwnerChoice.CLOSE, shop.tools)


def test_the_limits_hold_for_every_possible_start_date():
    """Month ends, leap days and year ends: no crash, and no limit broken."""
    for offset in range(0, 800, 3):
        shop = Shop(start=date(2027, 1, 1) + timedelta(days=offset))
        shop.next_days(21)
        with pytest.raises(RecoveryError):
            shop.next_days()
        for case in shop.session.cases.values():
            assert case.is_finished
            assert case.state.charges_used <= 3 and case.state.contacts_used <= 3


def test_indian_number_format():
    assert rupees(49900) == "₹499"
    assert rupees(299900) == "₹2,999"
    assert rupees(12345678900) == "₹12,34,56,789"
    assert rupees(150) == "₹1.50"
