"""Dates and money, written the way a customer reads them."""

from __future__ import annotations

from datetime import date


def long_date(when: date) -> str:
    return f"{when.strftime('%A')}, {when.day} {when.strftime('%B')}"


def rupees(amount_paise: int) -> str:
    """₹1,49,900 style grouping. Paise are shown only when there are any."""
    whole, paise = divmod(amount_paise, 100)
    digits = str(whole)
    head, tail = digits[:-3], digits[-3:]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    text = ",".join([*groups, tail])
    return f"₹{text}.{paise:02d}" if paise else f"₹{text}"
