"""Measures how well replies are understood: simple keywords against AI models.

    python -m backend.reply_evaluation.run_reply_test
    python -m backend.reply_evaluation.run_reply_test --models openai/gpt-oss-20b
    python -m backend.reply_evaluation.run_reply_test --keywords-only

Needs WINBACK_API_KEY in .env for the AI part. On a free plan each model takes
about 10 minutes. If the daily limit is reached, run it again tomorrow: it
continues where it stopped.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date

from backend.config.config_report import model_is_live
from backend.config.env_file_loader import ROOT
from backend.customer_replies.keyword_reply_reader import read_reply_with_keywords
from backend.llm.live_client import LiveClient
from backend.reply_evaluation.ai_answer_collector import (
    AINotAnswering,
    SavedAnswers,
    collect_answers,
)
from backend.reply_evaluation.reply_dataset import DATASET_TODAY, LabelledReply, load_replies
from backend.reply_evaluation.reply_scoring import Answer, ReaderScore, score_reader
from backend.reply_evaluation.score_report import REPORT_PATH, percent, save_reports

DEFAULT_MODELS = ["openai/gpt-oss-20b", "openai/gpt-oss-120b"]
SAVED_ANSWERS_PATH = ROOT / "storage" / "reply_test_answers.json"


def score_keywords(replies: list[LabelledReply]) -> ReaderScore:
    readings = [read_reply_with_keywords(reply.text, DATASET_TODAY) for reply in replies]
    return score_reader("Simple keywords", replies,
                        [Answer(reading.intent, reading.pay_on) for reading in readings])


def _show_progress(done: int, total: int) -> None:
    print(f"\r  {done} of {total} replies", end="" if done < total else "\n", flush=True)


def score_model(model: str, replies: list[LabelledReply]) -> ReaderScore | None:
    print(f"\nAsking {model}. This is slow on purpose, to stay inside free limits.")
    client = LiveClient(model=model)
    try:
        answers = collect_answers(client, replies, SavedAnswers(SAVED_ANSWERS_PATH, model),
                                  _show_progress)
    except AINotAnswering as problem:
        print(f"\n  Stopped: {problem}\n  The answers so far are saved. Run the same command "
              "later to continue. This model is left out of the report for now.")
        return None
    return score_reader(model, replies, answers)


def _print_summary(scores: list[ReaderScore]) -> None:
    print(f"\n{'reader':<26}{'correct':>16}{'harmful':>10}")
    for score in scores:
        correct = f"{score.correct} of {score.total} ({percent(score.correct / score.total)})"
        print(f"{score.reader:<26}{correct:>16}{score.harmful:>10}")


def main(arguments: list[str] | None = None) -> int:
    # A Windows console may not be able to show every character.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(description="Measure how well replies are understood.")
    parser.add_argument("--models", nargs="+", default=DEFAULT_MODELS)
    parser.add_argument("--keywords-only", action="store_true")
    options = parser.parse_args(arguments)

    replies = load_replies("test")
    scores = [score_keywords(replies)]
    complete = True

    if options.keywords_only:
        pass
    elif not model_is_live():
        print("No WINBACK_API_KEY in .env, so only the keyword reader is measured.")
        complete = False
    else:
        for model in options.models:
            score = score_model(model, replies)
            complete = complete and score is not None
            if score is not None:
                scores.append(score)

    save_reports(scores, date.today())
    _print_summary(scores)
    print(f"\nFull report: {REPORT_PATH.relative_to(ROOT)}")
    return 0 if complete else 1


if __name__ == "__main__":
    sys.exit(main())
