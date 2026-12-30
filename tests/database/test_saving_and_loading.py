from dataclasses import asdict

import pytest

from backend.database.session_store import SessionStore
from tests.live_recovery.shop import Shop


@pytest.fixture
def store(tmp_path):
    return SessionStore(tmp_path / "folder" / "winback.sqlite")


def test_everything_survives_a_restart(store, tmp_path):
    shop = Shop()
    for name, text in [("rahul", "salary on 6th"), ("priya", "tomorrow"),
                       ("fatima", "already paid"), ("vikram", "stop")]:
        shop.reply(name, text)
        store.save(shop.session)
        shop.next_days()
        store.save(shop.session)

    after_restart = SessionStore(tmp_path / "folder" / "winback.sqlite").load("test")
    assert asdict(after_restart) == asdict(shop.session)

    shop.session = after_restart
    shop.next_days(2)
    assert shop.case("rahul").status.value == "paid"


def test_unknown_sessions_are_none(store):
    assert store.load("nobody") is None


def test_start_again_leaves_nothing_behind(store):
    shop = Shop()
    shop.reply("rahul", "ok")
    store.save(shop.session)
    store.replace(Shop().session)
    assert [m.sender for m in store.load("test").messages_for("pay_rahul")] == ["winback"]


def test_only_old_sessions_are_deleted(store):
    store.save(Shop().session)
    assert store.delete_unused() == 0
    assert store.load("test") is not None
