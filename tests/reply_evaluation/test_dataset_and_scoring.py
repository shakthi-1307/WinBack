from datetime import date

import pytest

from backend.customer_replies.reply_intents import ReplyIntent as Intent
from backend.reply_evaluation.reply_dataset import LabelledReply, load_replies
from backend.reply_evaluation.reply_scoring import Answer, is_harmful, likely_range, score_reader
from backend.reply_evaluation.score_report import markdown_report

FIFTH, SIXTH = date(2027, 1, 5), date(2027, 1, 6)


def labelled(intent, pay_on=None, language="english"):
    return LabelledReply("test", language, "text", intent, pay_on)


def test_the_test_set_is_valid_and_covers_every_meaning():
    replies = load_replies("test")
    assert len(replies) >= 80
    assert {reply.intent for reply in replies} == set(Intent)
    assert len({reply.language for reply in replies}) == 4


def test_the_ai_part_fits_in_a_free_daily_limit():
    assert len(load_replies("test")) < 95


HEADER = "split,language,reply,correct_intent,correct_date\n"


@pytest.mark.parametrize("rows", [
    "test,english,hi,greeting,", "exam,english,hi,unclear,", "test,english,,unclear,",
    "test,english,ok,agrees,2027-01-05", "test,english,x,pay_later,2026-01-05",
    "test,english,x,pay_later,5th", "test,english,ok,agrees,\npractice,english,OK,agrees,"])
def test_bad_rows_are_refused(tmp_path, rows):
    path = tmp_path / "replies.csv"
    path.write_text(HEADER + rows + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="labelled_replies.csv"):
        load_replies("test", path)


@pytest.mark.parametrize("reply, answer, harmful", [
    (labelled(Intent.PAY_LATER, FIFTH), Answer(Intent.PAY_LATER, FIFTH), False),
    (labelled(Intent.PAY_LATER, SIXTH), Answer(Intent.PAY_LATER, FIFTH), True),
    (labelled(Intent.UNCLEAR), Answer(Intent.PAY_LATER, FIFTH), True),
    (labelled(Intent.ALREADY_PAID), Answer(Intent.AGREES, None), True),
    (labelled(Intent.ALREADY_PAID), Answer(Intent.UNCLEAR, None), False),
    (labelled(Intent.STOP_MESSAGES), Answer(Intent.UNCLEAR, None), True),
    (labelled(Intent.PAY_LATER, FIFTH), Answer(Intent.PAY_LATER, None), False)])
def test_which_mistakes_are_harmful(reply, answer, harmful):
    assert is_harmful(reply, answer) is harmful


def test_scores_add_up_and_the_report_lists_mistakes():
    replies = [labelled(Intent.AGREES), labelled(Intent.PAY_LATER, SIXTH, "tamil_mix")]
    score = score_reader("reader", replies, [Answer(Intent.AGREES, None),
                                             Answer(Intent.PAY_LATER, FIFTH)])
    assert (score.correct, score.total, score.harmful) == (1, 2, 1)
    assert score.by_language == {"english": (1, 1), "tamil_mix": (0, 1)}
    report = markdown_report([score], FIFTH)
    assert "1 of 2 (50%)" in report and "pay_later on 2027-01-05" in report


def test_the_likely_range():
    low, high = likely_range(80, 100)
    assert (round(low, 2), round(high, 2)) == (0.71, 0.87)


def test_an_answer_must_exist_for_every_reply():
    with pytest.raises(ValueError):
        score_reader("reader", [labelled(Intent.AGREES)], [])
