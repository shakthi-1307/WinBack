"""Reads a reply with keywords only. No AI.

Used in two places: when no AI key is set or the AI is down, and as the simple
baseline the AI has to beat. It says UNCLEAR rather than guess.
"""

from __future__ import annotations

import re
from datetime import date

from backend.customer_replies.reply_date_parser import find_payment_date
from backend.customer_replies.reply_intents import ReplyIntent, ReplyReading

MATCHED_CONFIDENCE = 0.8
UNMATCHED_CONFIDENCE = 0.3

_NOT_CANCEL = re.compile(r"\b(don't|dont|do not|not|never)\s+(want to\s+)?cancel")
_CANCEL = re.compile(
    r"\bcancel\b"
    r"|\b(stop|end|close)\s+(my\s+|the\s+|this\s+)?(subscription|membership|plan|autopay|account)\b"
    r"|\b(don't|dont|do not)\s+(want|need)\s+(this|it|the|my)\b"
    r"|\b(subscription|membership|plan)\s+(venam|vendam|vendaam|venda|nahi chahiye|band)\b"
)
_STOP_MESSAGES = re.compile(
    r"^\s*stop\s*[.!]*\s*$"
    r"|\bunsubscribe\b"
    r"|\bstop\s+(messag|msg|text|contact|sending|disturb|spam)"
    r"|\b(don't|dont|do not|never)\s+(message|msg|text|contact|disturb|call)\b"
    r"|\b(message|msg)\s+(pannadha|pannatha|pannadhinga|anupadha|mat karo|mat bhejo)\b"
)
_NOT_PAID = re.compile(
    r"\b(not|haven't|havent|didn't|didnt|have not|never)\s+(yet\s+|been\s+)?(paid|pay)\b"
    r"|\b(pay|payment)\s+(pannala|pannale|nahi)\b"
)
_ALREADY_PAID = re.compile(
    r"\balready\s+(paid|pay|done|pay pann?iten)\b"
    r"|\bpaid\s+(already|it|yesterday|today|this)\b"
    r"|\bi(\s+have|'ve)?\s+paid\b"
    r"|\bpayment\s+(is\s+)?(done|completed|over|ho gaya|ho gayi|panniten|pannitten)\b"
    r"|\b(kattiten|kattitten|katiten|pay panniten|pay pannitten|paise de diye|de diya|bhar diya)\b"
)
_CHANGE_METHOD = re.compile(
    r"\b(upi|gpay|google pay|phonepe|phone pe|paytm|net ?banking)\b"
    r"|\b(another|different|other|new|change)\s+(my\s+)?(card|method|account|bank)\b"
    r"|\b(send|share|give)\b.{0,15}\blink\b"
    r"|\blink\s+(anupu|anuppu|bhejo|send)\b"
)
_PAY_LATER = re.compile(
    r"\b(later|salary|sambalam|tankhwah|next month|few days|some time|low balance|no money|no balance|"
    r"kaasu illa|paisa nahi|paise nahi)\b"
    r"|\b(don't|dont|do not)\s+have\s+(any\s+|enough\s+)?(money|cash|balance)\b"
    r"|\b(will|i'll|can)\s+pay\b|\bpay\s+(panren|panuren|pannuren|karunga|kar dunga)\b"
)
_QUESTION_OR_REFUSAL = re.compile(
    r"^\s*(why|what|who|how|when|where|yen|enna|kyu|kyun|kya)\b"
    r"|\b(don't|dont|do not|never)\s+(charge|debit|deduct|take|try|retry)\b"
)
"""A date inside these is not a promise to pay: "why did you charge me on 5th"."""
_AGREES = re.compile(
    r"^\s*(ok|okay|okey|k|sure|fine|yes|yeah|yep|done|good|great|sari|seri|haan|ha|theek hai|thik hai|"
    r"no problem|sounds good|go ahead)"
    r"(\s+(da|bro|sir|madam|ji|thanks|thank you|that works|fine|sure|go ahead))*\s*[.!]*\s*$"
)


def _matched(intent: ReplyIntent, pay_on: date | None = None) -> ReplyReading:
    return ReplyReading(intent=intent, confidence=MATCHED_CONFIDENCE, pay_on=pay_on)


def asks_to_stop_messages(text: str) -> bool:
    """Checked before the AI as well: an opt-out must work even if the AI is
    down or misreads it."""
    return bool(_STOP_MESSAGES.search(text.lower().replace("’", "'")))


def read_reply_with_keywords(text: str, today: date) -> ReplyReading:
    lowered = text.lower().replace("’", "'")

    if asks_to_stop_messages(lowered):
        return _matched(ReplyIntent.STOP_MESSAGES)
    if _CANCEL.search(lowered) and not _NOT_CANCEL.search(lowered):
        return _matched(ReplyIntent.WANTS_TO_CANCEL)
    if _ALREADY_PAID.search(lowered) and not _NOT_PAID.search(lowered):
        return _matched(ReplyIntent.ALREADY_PAID)

    if _QUESTION_OR_REFUSAL.search(lowered):
        return ReplyReading(intent=ReplyIntent.UNCLEAR, confidence=UNMATCHED_CONFIDENCE)

    pay_on = find_payment_date(lowered, today)
    if pay_on is not None:
        return _matched(ReplyIntent.PAY_LATER, pay_on)
    if _CHANGE_METHOD.search(lowered):
        return _matched(ReplyIntent.CHANGE_METHOD)
    if _PAY_LATER.search(lowered):
        return _matched(ReplyIntent.PAY_LATER)
    if _AGREES.search(lowered):
        return _matched(ReplyIntent.AGREES)

    return ReplyReading(intent=ReplyIntent.UNCLEAR, confidence=UNMATCHED_CONFIDENCE)
