"""Kural 26: iş günü hesabı."""

from __future__ import annotations

from datetime import date, timedelta

from .calendar import holiday_weight


def count_workdays(start: date, end: date, saturday: bool = False) -> float:
    """start ve end dahil iş günü sayısı. Bayramlar düşülür, yarım gün 0,5 sayılır."""
    if end < start:
        return 0.0
    total = 0.0
    d = start
    while d <= end:
        wd = d.weekday()  # 0=Pzt … 5=Cmt, 6=Paz
        if wd < 5 or (saturday and wd == 5):
            total += 1.0 - holiday_weight(d)
        d += timedelta(days=1)
    return total
