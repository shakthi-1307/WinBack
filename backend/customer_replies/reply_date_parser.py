"""Finds the payment date in a short reply: "salary on 5th", "nalaiku", "in 3 days".

Plain code, no AI. Understands English plus common Tamil and Hindi words
typed in English letters. Returns None when unsure, because a wrong date
means a charge on a day the customer never agreed to.
"""

from __future__ import annotations

import calendar
import re
from datetime import date, timedelta

MONTHS = {name.lower(): number for number, name in enumerate(calendar.month_abbr) if name}
WEEKDAYS = {name.lower(): number for number, name in enumerate(calendar.day_name)}

_MONTH = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
_ORDINAL = r"(?:st|nd|rd|th)"

_DAY_THEN_MONTH = re.compile(rf"\b(\d{{1,2}}){_ORDINAL}?\s*(?:of\s+)?{_MONTH}\b")
_MONTH_THEN_DAY = re.compile(rf"\b{_MONTH}\s*(\d{{1,2}}){_ORDINAL}?\b")
_NUMERIC = re.compile(r"\b(\d{1,2})[/-](\d{1,2})(?:[/-]\d{2,4})?\b")
_IN_DAYS = re.compile(
    r"\b(?:in|after|within)\s+(\d{1,2})\s+days?\b"
    r"|\b(\d{1,2})\s+(?:days?|naal|naalu|din)\s*(?:later|after|kazhichu|kalichu|baad|mein|me|la)\b"
)
_IN_WEEKS = re.compile(r"\b(?:in|after)\s+(\d)\s+weeks?\b|\b(\d)\s+weeks?\s+later\b")
_DAY_OF_MONTH = re.compile(
    rf"\b(\d{{1,2}}){_ORDINAL}\b"
    r"|\b(?:on|by|date)\s+(\d{1,2})\b(?!\s*(?:days?|rs|rupees|%|:))"
    r"|\b(\d{1,2})\s*(?:ku|kku|tarikh|tareekh|tareek|thethi|ko)\b"
)
_DAY_AFTER_TOMORROW = re.compile(r"\b(day after tomorrow|naalaikku marunaal|parso|parson)\b")
_TOMORROW = re.compile(r"\b(tomorrow|tmrw|tmr|nalaiku|nalaikku|naalaiku|naalaikku|kal)\b")
_TODAY = re.compile(r"\b(today|innaiku|innaikku|inniku|aaj)\b|\b(?:try|retry|charge)(?: it)?(?: again)? now\b")
_NEXT_WEEK = re.compile(r"\b(next week|adutha vaaram|agle hafte)\b")
_NEGATIVE = re.compile(r"\b(no|not|dont|don't|cant|can't|cannot|won't|wont|illa|illai|nahi|nahin|mudiyadhu|mudiyathu)\b")


def _safe_date(year: int, month: int, day: int) -> date | None:
    try:
        return date(year, month, day)
    except ValueError:
        return None


def _next_day_and_month(day: int, month: int, today: date) -> date | None:
    this_year = _safe_date(today.year, month, day)
    if this_year and this_year >= today:
        return this_year
    return _safe_date(today.year + 1, month, day)


def _next_day_of_month(day: int, today: date) -> date | None:
    """The 5th of this month if it is still ahead, otherwise of next month."""
    if not 1 <= day <= 31:
        return None
    year, month = today.year, today.month
    for _ in range(3):
        candidate = _safe_date(year, month, day)
        if candidate and candidate >= today:
            return candidate
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return None


def find_payment_date(text: str, today: date) -> date | None:
    lowered = text.lower().replace("’", "'")

    if match := _DAY_THEN_MONTH.search(lowered):
        return _next_day_and_month(int(match[1]), MONTHS[match[2]], today)
    if match := _MONTH_THEN_DAY.search(lowered):
        return _next_day_and_month(int(match[2]), MONTHS[match[1]], today)
    if match := _NUMERIC.search(lowered):
        day, month = int(match[1]), int(match[2])
        return _next_day_and_month(day, month, today) if 1 <= month <= 12 else None
    if match := _IN_DAYS.search(lowered):
        return today + timedelta(days=int(match[1] or match[2]))
    if match := _IN_WEEKS.search(lowered):
        return today + timedelta(weeks=int(match[1] or match[2]))
    if match := _DAY_OF_MONTH.search(lowered):
        return _next_day_of_month(int(next(g for g in match.groups() if g)), today)
    if _DAY_AFTER_TOMORROW.search(lowered):
        return today + timedelta(days=2)
    if _TOMORROW.search(lowered):
        return today + timedelta(days=1)
    for name, number in WEEKDAYS.items():
        # "Next Friday" means different days to different people. Better to ask.
        if re.search(rf"\bnext\s+{name}\b", lowered):
            return None
        if re.search(rf"\b{name}\b", lowered):
            return today + timedelta(days=(number - today.weekday()) % 7 or 7)
    if _NEXT_WEEK.search(lowered):
        return today + timedelta(days=7)
    # "No money today" must never be read as "charge me today".
    if _TODAY.search(lowered) and not _NEGATIVE.search(lowered):
        return today
    return None
