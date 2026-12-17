from datetime import date

import pandas as pd

from holicast import BridgeDays, RamadanPhase
from holicast.calendars import CalendarDate, observations_as_of


def frame(start, periods=24, freq="D", tz=None):
    return pd.DataFrame({"load": 0}, index=pd.date_range(start, periods=periods, freq=freq, tz=tz))


def test_known_at():
    records = (
        CalendarDate(date(2025, 3, 30), "Eid", "estimated", date(2025, 3, 1)),
        CalendarDate(date(2025, 3, 31), "Eid", "confirmed", date(2025, 3, 30)),
    )
    assert observations_as_of(records, date(2025, 3, 20)) == records[:1]
    assert observations_as_of(records, date(2025, 3, 31)) == records[1:]


def test_bridge_uses_publication_cutoff():
    records = (
        CalendarDate(date(2024, 7, 4), "Event", "estimated", date(2024, 6, 1)),
        CalendarDate(date(2024, 7, 8), "Event", "confirmed", date(2024, 7, 5)),
    )
    X = frame("2024-07-05", periods=1)
    early = BridgeDays(records=records, cutoff=date(2024, 7, 3)).fit_transform(X)
    late = BridgeDays(records=records, cutoff=date(2024, 7, 6)).fit_transform(X)
    assert early.iloc[0, 0] == 1
    assert late.iloc[0, 0] == 0


def test_ramadan_estimated_period():
    result = RamadanPhase().fit_transform(frame("2025-03-01", 31))
    assert result["ramadan_start"].sum() == 10
    assert result["ramadan_last_ten"].sum() == 10
    assert result["eid"].sum() == 1
