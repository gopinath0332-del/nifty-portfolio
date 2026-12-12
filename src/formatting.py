"""
src/formatting.py
=================
Indian number formatting (lakh / crore digit grouping) for reports.

    inr(2398494)          -> "23,98,494"
    inr(1234567.891, 2)   -> "12,34,567.89"
    inr(-32330.15, 2)     -> "-32,330.15"
    inr(42459.6, 0, True) -> "+42,460"
    rs(-52302.4)          -> "-₹52,302"   (sign before the rupee symbol)
"""

from __future__ import annotations


def inr(value: float, decimals: int = 0, sign: bool = False) -> str:
    """Format a number with Indian digit grouping (last 3 digits, then groups of 2)."""
    text = f"{abs(float(value)):.{decimals}f}"
    int_part, _, frac = text.partition(".")

    if len(int_part) > 3:
        head, tail = int_part[:-3], int_part[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        int_part = ",".join(groups + [tail])

    body = int_part + (f".{frac}" if frac else "")
    is_zero = float(text) == 0.0
    if value < 0 and not is_zero:
        return "-" + body
    return ("+" if sign else "") + body


def rs(value: float, decimals: int = 0, sign: bool = False) -> str:
    """Rupee amount with Indian grouping and the sign before the symbol: -₹52,302 / +₹1,250."""
    body = inr(value, decimals, sign)
    if body[:1] in "+-":
        return body[0] + "₹" + body[1:]
    return "₹" + body
