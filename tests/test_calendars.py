from datetime import date

from holicast.calendars import CalendarDate, country_dates, observations_as_of


def test_calendar_snapshot_has_estimated_status():
    events = country_dates("US", [2024])
    assert events
    assert all(event.status == "estimated" for event in events)


def test_revision_across_year_boundary():
    estimate = CalendarDate(date(2024, 12, 31), "Event", "estimated", date(2024, 12, 1), "event")
    revision = CalendarDate(date(2025, 1, 1), "Event", "confirmed", date(2024, 12, 30), "event")
    assert observations_as_of((estimate, revision), date(2024, 12, 15)) == (estimate,)
    assert observations_as_of((estimate, revision), date(2024, 12, 31)) == (revision,)
