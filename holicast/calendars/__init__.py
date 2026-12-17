"""Calendar dates and point-in-time observations."""

from dataclasses import dataclass
from datetime import date
from typing import Literal

import holidays
from hijridate import Gregorian


@dataclass(frozen=True)
class CalendarDate:
    day: date
    name: str
    status: Literal["confirmed", "estimated"]
    known_at: date | None = None
    event_id: str | None = None

    def __post_init__(self):
        if self.status not in ("confirmed", "estimated"):
            raise ValueError("Calendar status must be confirmed or estimated")


def country_dates(country: str, years, subdivision=None) -> tuple[CalendarDate, ...]:
    """Return the library's calendar snapshot, treating it as an estimate."""
    calendar = holidays.country_holidays(country, subdiv=subdivision, years=years)
    return tuple(CalendarDate(day, name, "estimated") for day, name in sorted(calendar.items()))


def observations_as_of(records, cutoff: date) -> tuple[CalendarDate, ...]:
    """Select the most recent published observation for each named annual event."""
    latest: dict[tuple[str, int] | str, CalendarDate] = {}
    for record in sorted(records, key=lambda item: item.known_at or date.min):
        if record.known_at is not None and record.known_at <= cutoff:
            key = record.event_id or (record.name, record.day.year)
            latest[key] = record
    return tuple(sorted(latest.values(), key=lambda item: item.day))


def hijri_day(day: date):
    """Convert a local civil date to an estimated Umm al-Qura date."""
    return Gregorian(day.year, day.month, day.day).to_hijri()
