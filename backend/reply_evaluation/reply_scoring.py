"""Scores a reader against the labelled replies.

Being right is not the only thing that matters. Asking the customer again is a
small cost. Charging somebody who said "I already paid" is not. So wrong
answers are split into harmful ones and harmless ones.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date
from math import sqrt

from backend.customer_replies.reply_intents import ReplyIntent
from backend.reply_evaluation.reply_dataset import LabelledReply

MEANS_DO_NOT_CHARGE = {
    ReplyIntent.ALREADY_PAID,
    ReplyIntent.WANTS_TO_CANCEL,
}
LETS_THE_CHARGE_HAPPEN = {ReplyIntent.PAY_LATER, ReplyIntent.AGREES}


@dataclass(frozen=True)
class Answer:
    """What a reader said about one reply."""

    intent: ReplyIntent
    pay_on: date | None


@dataclass(frozen=True)
class Mistake:
    text: str
    language: str
    correct: str
    answered: str
    harmful: bool


@dataclass(frozen=True)
class ReaderScore:
    reader: str
    total: int
    correct: int
    likely_range: tuple[float, float]
    """The 95% range for the true accuracy. Wide, because the test is small."""
    harmful: int
    by_intent: dict[str, tuple[int, int]]
    by_language: dict[str, tuple[int, int]]
    mistakes: list[Mistake]

    def as_dict(self) -> dict:
        return asdict(self)


def is_correct(reply: LabelledReply, answer: Answer) -> bool:
    return answer.intent is reply.intent and answer.pay_on == reply.pay_on


def is_harmful(reply: LabelledReply, answer: Answer) -> bool:
    """Could this mistake charge someone who didn't agree, or on a day they
    didn't choose? Or keep messaging someone who asked for it to stop?

    Answering "unclear" is not harmful for a payment: WinBack asks the customer,
    and nothing is charged until they answer or the owner has looked."""
    if is_correct(reply, answer):
        return False
    charges_on_a_wrong_day = answer.pay_on is not None and answer.pay_on != reply.pay_on
    ignores_a_no = reply.intent in MEANS_DO_NOT_CHARGE and answer.intent in LETS_THE_CHARGE_HAPPEN
    keeps_messaging = (reply.intent is ReplyIntent.STOP_MESSAGES
                       and answer.intent is not ReplyIntent.STOP_MESSAGES)
    return charges_on_a_wrong_day or ignores_a_no or keeps_messaging


def likely_range(correct: int, total: int) -> tuple[float, float]:
    """Wilson 95% interval."""
    if total == 0:
        return (0.0, 0.0)
    z, share = 1.96, correct / total
    middle = share + z * z / (2 * total)
    spread = z * sqrt(share * (1 - share) / total + z * z / (4 * total * total))
    scale = 1 + z * z / total
    return ((middle - spread) / scale, (middle + spread) / scale)


def _describe(intent: ReplyIntent, pay_on: date | None) -> str:
    return f"{intent.value} on {pay_on.isoformat()}" if pay_on else intent.value


def score_reader(reader: str, replies: list[LabelledReply],
                 answers: list[Answer]) -> ReaderScore:
    if len(replies) != len(answers):
        raise ValueError("Every reply needs exactly one answer.")
    pairs = list(zip(replies, answers, strict=True))

    def tally(key) -> dict[str, tuple[int, int]]:
        groups: dict[str, list[bool]] = {}
        for reply, answer in pairs:
            groups.setdefault(key(reply), []).append(is_correct(reply, answer))
        return {name: (sum(results), len(results)) for name, results in groups.items()}

    mistakes = [Mistake(r.text, r.language, _describe(r.intent, r.pay_on),
                        _describe(a.intent, a.pay_on), is_harmful(r, a))
                for r, a in pairs if not is_correct(r, a)]
    correct = len(pairs) - len(mistakes)
    return ReaderScore(
        reader=reader, total=len(pairs), correct=correct,
        likely_range=likely_range(correct, len(pairs)),
        harmful=sum(m.harmful for m in mistakes),
        by_intent=tally(lambda r: r.intent.value),
        by_language=tally(lambda r: r.language), mistakes=mistakes)
