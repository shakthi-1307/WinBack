from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from backend.api.app import app


@pytest.fixture
def visitor():
    with TestClient(app) as client:
        client.get("/api/recovery")
        yield client


def reply(client, text, payment="pay_rahul", message_id="message-1"):
    return client.post(f"/api/payments/{payment}/replies",
                       json={"message_id": message_id, "text": text})


def test_a_visitor_starts_with_seven_payments(visitor):
    body = visitor.get("/api/recovery").json()
    assert len(body["payments"]) == 7
    assert body["day"] == 0


def test_a_reply_changes_the_plan(visitor):
    body = reply(visitor, "send me a upi link").json()
    assert body["status"] == "waiting_for_customer"
    assert body["last_reply"]["intent"] == "change_method"
    assert body["can_pay"] is True
    assert visitor.post("/api/payments/pay_rahul/pay").json()["status"] == "paid"


def test_visitors_cannot_see_each_other(visitor):
    visitor.post("/api/recovery/next-day")
    with TestClient(app) as other:
        assert other.get("/api/recovery").json()["day"] == 0
    assert visitor.get("/api/recovery").json()["day"] == 1


def test_a_made_up_cookie_is_not_accepted():
    with TestClient(app, cookies={"winback_visitor": "guess"}) as client:
        response = client.get("/api/recovery")
        assert "guess" not in response.headers["set-cookie"]


def test_the_cookie_is_hidden_from_scripts(visitor):
    assert "httponly" in visitor.get("/api/recovery").headers["set-cookie"].lower()


def test_many_clicks_at_once_each_count_once(visitor):
    with ThreadPoolExecutor(8) as pool:
        codes = list(pool.map(lambda _: visitor.post("/api/recovery/next-day").status_code, range(8)))
    assert codes == [200] * 8
    assert visitor.get("/api/recovery").json()["day"] == 8


def test_the_same_reply_sent_many_times_counts_once(visitor):
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(lambda _: reply(visitor, "ok"), range(6)))
    messages = visitor.get("/api/payments/pay_rahul").json()["messages"]
    assert sum(m["sender"] == "customer" for m in messages) == 1


def test_pause_and_resume(visitor):
    visitor.post("/api/recovery/pause")
    refused = visitor.post("/api/recovery/next-day")
    assert refused.status_code == 409 and "paused" in refused.json()["detail"]
    visitor.post("/api/recovery/resume")
    assert visitor.post("/api/recovery/next-day").status_code == 200


def test_start_again(visitor):
    visitor.post("/api/recovery/next-day")
    assert visitor.post("/api/recovery/start-again").json()["day"] == 0


def test_it_stops_after_21_days(visitor):
    for _ in range(21):
        body = visitor.post("/api/recovery/next-day").json()
    assert body["is_over"]
    assert visitor.post("/api/recovery/next-day").status_code == 409


@pytest.mark.parametrize("body", [
    {}, {"message_id": "message-1", "text": "   "}, {"message_id": "x", "text": "ok"},
    {"message_id": "message-1", "text": "a" * 501}])
def test_bad_replies_are_refused(visitor, body):
    assert visitor.post("/api/payments/pay_rahul/replies", json=body).status_code == 422


def test_unknown_payment(visitor):
    assert visitor.get("/api/payments/nope").status_code == 404


def test_owner_decision(visitor):
    reply(visitor, "already paid")
    body = visitor.post("/api/payments/pay_rahul/owner-decision",
                        json={"choice": "mark_paid"}).json()
    assert body["status"] == "paid"


def test_every_rule_in_the_code_is_explained(visitor):
    from pathlib import Path

    import backend.guardrails.rules as rules

    source = "".join(p.read_text(encoding="utf-8")
                     for p in Path(rules.__path__[0]).glob("*_rule.py"))
    explained = visitor.get("/api/safety-rules").json()["rules"]
    assert len(explained) == source.count("Verdict(False,")
    assert all(f'"{rule["code"]}"' in source for rule in explained)


def test_the_page_and_its_files_are_served(visitor):
    import re

    page = visitor.get("/")
    assert page.status_code == 200
    for path in re.findall(r'(?:href|src)="(/(?:styles|scripts)[^"]+)"', page.text):
        assert visitor.get(path).status_code == 200, path


def test_health_never_reveals_keys(visitor):
    assert visitor.get("/api/health").json() == {
        "ok": True, "ai_connected": False, "razorpay_test_mode_connected": False}
