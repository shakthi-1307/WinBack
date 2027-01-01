"""Loads the labelled replies: what a customer wrote, and what it really means.

They live in labelled_replies.csv, which opens in Excel. Two kinds of rows:

- practice: may be used while improving the keyword reader or the AI prompt
- test:     only for measuring. Changing a reader because of a test row
            makes the score meaningless.

Labelling rules
---------------
- A date is filled in only when the customer named one exact day.
- "Later" with no day is pay_later with an empty date: WinBack should ask.
- A question is unclear, even if it contains a date.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from backend.customer_replies.reply_intents import ReplyIntent

DATASET_PATH = Path(__file__).with_name("labelled_replies.csv")

DATASET_TODAY = date(2027, 1, 4)
"""Every reply is read as if it were written on this Monday, so the correct
date for "thursday" never changes."""

SPLITS = {"practice", "test"}


@dataclass(frozen=True)
class LabelledReply:
    split: str
    language: str
    text: str
    intent: ReplyIntent
    pay_on: date | None


def _read_row(line: int, row: dict[str, str]) -> LabelledReply:
    try:
        reply = LabelledReply(
            split=row["split"].strip(), language=row["language"].strip(),
            text=row["reply"].strip(), intent=ReplyIntent(row["correct_intent"].strip()),
            pay_on=date.fromisoformat(row["correct_date"].strip()) if row["correct_date"].strip() else None)
    except (KeyError, AttributeError, ValueError) as error:
        raise ValueError(f"labelled_replies.csv, line {line}: {error}") from error

    if reply.split not in SPLITS or not reply.text:
        raise ValueError(f"labelled_replies.csv, line {line}: split must be practice or test, "
                         "and the reply cannot be empty")
    if reply.pay_on and (reply.intent is not ReplyIntent.PAY_LATER or reply.pay_on < DATASET_TODAY):
        raise ValueError(f"labelled_replies.csv, line {line}: only pay_later can have a date, "
                         "and it cannot be in the past")
    return reply


def load_replies(split: str, path: Path = DATASET_PATH) -> list[LabelledReply]:
    with path.open(encoding="utf-8-sig", newline="") as file:
        replies = [_read_row(line, row) for line, row in enumerate(csv.DictReader(file), start=2)]

    texts = [reply.text.lower() for reply in replies]
    repeated = {text for text in texts if texts.count(text) > 1}
    if repeated:
        raise ValueError(f"labelled_replies.csv has the same reply twice: {sorted(repeated)}")
    return [reply for reply in replies if reply.split == split]
