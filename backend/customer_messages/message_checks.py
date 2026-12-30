"""Checks AI-written wording before a customer can see it. Plain code.

The AI writes words around fixed placeholders. If it writes a number, a link,
a promise about money, or drops a needed placeholder, its text is thrown away
and the standard template is sent instead.
"""

from __future__ import annotations

import re

MAX_LENGTH = 320
ALLOWED_PLACEHOLDERS = {"name", "amount", "date", "business"}

_PLACEHOLDER = re.compile(r"\{(\w*)\}")
_LINK = re.compile(r"https?:|www\.|\.(com|in|net|org)\b", re.I)
_MONEY_PROMISE = re.compile(
    r"\b(refund|discount|waive|waiver|free|offer|cashback|guarantee|penalty|"
    r"late fee|legal|police|court)\w*\b", re.I)


def placeholders_in(text: str) -> set[str]:
    return set(_PLACEHOLDER.findall(text))


def is_safe_wording(text: str, template: str) -> bool:
    """True only if the AI's text can replace the template without risk."""
    used = placeholders_in(text)
    without_placeholders = _PLACEHOLDER.sub("", text)
    needed = placeholders_in(template) & {"amount", "date"}

    return (
        0 < len(text.strip()) <= MAX_LENGTH
        and used <= ALLOWED_PLACEHOLDERS
        and used <= placeholders_in(template) | {"name", "business"}
        and needed <= used
        and "{" not in without_placeholders
        and "}" not in without_placeholders
        and not any(character.isdigit() for character in without_placeholders)
        and "₹" not in without_placeholders
        and not _LINK.search(text)
        and not _MONEY_PROMISE.search(text)
    )


def fill_in(text: str, values: dict[str, str]) -> str:
    """Replaces placeholders one by one. `str.format` is avoided because it
    would let braces in the text reach into Python objects."""
    return _PLACEHOLDER.sub(lambda match: values.get(match[1], ""), text)
