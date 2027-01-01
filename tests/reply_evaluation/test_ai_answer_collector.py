import pytest

from backend.customer_replies.reply_intents import ReplyIntent
from backend.reply_evaluation.ai_answer_collector import (
    AINotAnswering,
    SavedAnswers,
    collect_answers,
)
from backend.reply_evaluation.reply_dataset import LabelledReply
from tests.fake_ai import FakeAI

GOOD = {"intent": "agrees", "pay_on": None, "confidence": 0.9}


class FakeModel(FakeAI):
    retry_after_seconds: float | None = None

    def close_circuit(self):
        pass

    def complete_json(self, *arguments):
        self.usage.calls += 1
        return super().complete_json(*arguments)


def replies(*texts):
    return [LabelledReply("test", "english", text, ReplyIntent.AGREES, None) for text in texts]


@pytest.fixture
def saved(tmp_path):
    return SavedAnswers(tmp_path / "answers.json", "model")


def test_answers_are_saved_and_not_asked_twice(saved, tmp_path):
    collect_answers(FakeModel(GOOD), replies("a", "b"), saved, wait=lambda _: None)
    second = FakeModel(GOOD)
    reopened = SavedAnswers(tmp_path / "answers.json", "model")
    answers = collect_answers(second, replies("a", "b"), reopened, wait=lambda _: None)
    assert second.usage.calls == 0 and len(answers) == 2


def test_another_model_never_reuses_answers(saved, tmp_path):
    collect_answers(FakeModel(GOOD), replies("a"), saved, wait=lambda _: None)
    assert SavedAnswers(tmp_path / "answers.json", "other").get("a") is None


def test_a_short_limit_is_waited_out(saved):
    waits, model = [], FakeModel({}, GOOD)
    model.retry_after_seconds = 12
    collect_answers(model, replies("a"), saved, wait=waits.append)
    assert waits == [12]


def test_keywords_never_stand_in_for_the_ai(saved):
    """"salary on 5th" is easy for keywords. It must still count as no answer."""
    with pytest.raises(AINotAnswering):
        collect_answers(FakeModel({}), replies("salary on 5th"), saved, wait=lambda _: None)
    assert saved.get("salary on 5th") is None


def test_a_daily_limit_stops_at_once_but_keeps_what_it_has(saved):
    waits, model = [], FakeModel(GOOD, {})
    model.retry_after_seconds = 3600
    with pytest.raises(AINotAnswering):
        collect_answers(model, replies("a", "b"), saved, wait=waits.append)
    assert saved.get("a") is not None
    assert 3600 not in waits
