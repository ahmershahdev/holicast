"""Stable-schema sktime calendar transformers."""

from datetime import timedelta

import exchange_calendars as xcals
import numpy as np
import pandas as pd
from sktime.transformations.base import BaseTransformer

from holicast.calendars import country_dates, hijri_day, observations_as_of


def civil_dates(index):
    if isinstance(index, pd.PeriodIndex):
        index = index.to_timestamp()
    if not isinstance(index, pd.DatetimeIndex):
        raise TypeError("Calendar features require a DatetimeIndex or PeriodIndex")
    return index.date


def calendar_events(country, years, subdivision, records, cutoff):
    if records is None:
        return country_dates(country, years, subdivision)
    if cutoff is None:
        raise ValueError("A cutoff is required for dated calendar records")
    return observations_as_of(records, cutoff)


class _CalendarTransformer(BaseTransformer):
    _tags = {
        "scitype:transform-input": "Series",
        "scitype:transform-output": "Series",
        "X_inner_mtype": "pd.DataFrame",
        "fit_is_empty": True,
        "capability:missing_values": True,
        "capability:unequal_length": True,
        "capability:multivariate": True,
        "transform-returns-same-time-index": True,
        "X-y-must-have-same-index": False,
        "enforce_index_type": [pd.DatetimeIndex, pd.PeriodIndex],
        "tests:skip_by_name": ["test_categorical_X_passes", "test_categorical_y_raises_error"],
    }


class HolidayDistance(_CalendarTransformer):
    """Capped distances to the nearest previous and next holiday in civil days.

    Examples
    --------
    >>> import pandas as pd
    >>> from holicast import HolidayDistance
    >>> X = pd.DataFrame({"load": [0]}, index=pd.date_range("2024-12-25", periods=1))
    >>> HolidayDistance().fit_transform(X)["holiday"].iloc[0].item()
    1
    """

    def __init__(self, country="US", subdivision=None, window=7, records=None, cutoff=None):
        self.country = country
        self.subdivision = subdivision
        self.window = window
        self.records = records
        self.cutoff = cutoff
        super().__init__()

    def _transform(self, X, y=None):
        if not isinstance(self.window, int) or self.window < 1:
            raise ValueError("window must be a positive integer")
        days = civil_dates(X.index)
        if not len(days):
            return pd.DataFrame(index=X.index, columns=["holiday", "days_since", "days_until"])
        first = min(days) - timedelta(days=self.window)
        last = max(days) + timedelta(days=self.window)
        events = calendar_events(
            self.country,
            range(first.year, last.year + 1),
            self.subdivision,
            self.records,
            self.cutoff,
        )
        dates = np.array([event.day.toordinal() for event in events], dtype=int)
        values = np.array([day.toordinal() for day in days])
        positions = np.searchsorted(dates, values)
        previous = np.searchsorted(dates, values, side="right") - 1
        padded = np.r_[-(10**9), dates, 10**9]
        since = np.minimum(values - padded[previous + 1], self.window + 1)
        until = np.minimum(padded[positions + 1] - values, self.window + 1)
        return pd.DataFrame(
            {"holiday": (since == 0).astype(int), "days_since": since, "days_until": until},
            index=X.index,
        )

    @classmethod
    def get_test_params(cls, parameter_set="default"):
        return [{}, {"country": "GB", "window": 3}]


class BridgeDays(_CalendarTransformer):
    """Flag working days between a holiday and a weekend or another holiday.

    Examples
    --------
    >>> import pandas as pd
    >>> from holicast import BridgeDays
    >>> X = pd.DataFrame({"x": [0]}, index=pd.date_range("2024-07-05", periods=1))
    >>> BridgeDays().fit_transform(X)["bridge_day"].iloc[0].item()
    1
    """

    def __init__(self, country="US", subdivision=None, weekend=(5, 6), records=None, cutoff=None):
        self.country = country
        self.subdivision = subdivision
        self.weekend = weekend
        self.records = records
        self.cutoff = cutoff
        super().__init__()

    def _transform(self, X, y=None):
        days = civil_dates(X.index)
        years = {
            adjacent.year
            for day in days
            for adjacent in (day - timedelta(days=1), day, day + timedelta(days=1))
        }
        events = calendar_events(self.country, years, self.subdivision, self.records, self.cutoff)
        dates = {event.day for event in events}

        def closed(day):
            return day in dates or day.weekday() in self.weekend

        flags = [
            not closed(day) and closed(day - timedelta(days=1)) and closed(day + timedelta(days=1))
            for day in days
        ]
        return pd.DataFrame({"bridge_day": np.asarray(flags, dtype=int)}, index=X.index)

    @classmethod
    def get_test_params(cls, parameter_set="default"):
        return [{}, {"country": "AE", "weekend": (4, 5)}]


class RamadanPhase(_CalendarTransformer):
    """Encode estimated Ramadan phases and the first day of Shawwal.

    Examples
    --------
    >>> import pandas as pd
    >>> from holicast import RamadanPhase
    >>> X = pd.DataFrame({"x": [0]}, index=pd.date_range("2025-03-01", periods=1))
    >>> RamadanPhase().fit_transform(X)["ramadan_start"].iloc[0].item()
    1
    """

    def __init__(self, offset=0):
        self.offset = offset
        super().__init__()

    def _transform(self, X, y=None):
        phases = []
        for day in civil_dates(X.index):
            lunar = hijri_day(day - timedelta(days=self.offset))
            ramadan = lunar.month == 9
            length = lunar.month_length() if ramadan else 30
            phases.append(
                (
                    ramadan and lunar.day <= 10,
                    ramadan and 10 < lunar.day <= length - 10,
                    ramadan and lunar.day > length - 10,
                    lunar.month == 10 and lunar.day == 1,
                )
            )
        return pd.DataFrame(
            phases,
            index=X.index,
            dtype=int,
            columns=["ramadan_start", "ramadan_middle", "ramadan_last_ten", "eid"],
        )

    @classmethod
    def get_test_params(cls, parameter_set="default"):
        return [{}, {"offset": 1}]


class MarketClosure(_CalendarTransformer):
    """Encode exchange closures, shortened sessions, and reopening after a break.

    Examples
    --------
    >>> import pandas as pd
    >>> from holicast import MarketClosure
    >>> X = pd.DataFrame({"x": [0]}, index=pd.date_range("2024-11-28", periods=1))
    >>> MarketClosure().fit_transform(X)["market_closed"].iloc[0].item()
    1
    """

    def __init__(self, exchange="XNYS", long_closure=2):
        self.exchange = exchange
        self.long_closure = long_closure
        super().__init__()

    def _transform(self, X, y=None):
        days = civil_dates(X.index)
        columns = ["market_closed", "market_half_day", "market_reopening"]
        if not len(days):
            return pd.DataFrame(index=X.index, columns=columns, dtype=int)
        if self.long_closure < 1:
            raise ValueError("long_closure must be positive")
        calendar = xcals.get_calendar(
            self.exchange,
            start=str(min(days) - timedelta(days=self.long_closure + 7)),
            end=str(max(days) + timedelta(days=7)),
        )
        sessions = set(calendar.sessions.date)
        half = set(calendar.early_closes.date)
        rows = [
            (
                day not in sessions,
                day in half,
                day in sessions
                and all(
                    day - timedelta(days=offset) not in sessions
                    for offset in range(1, self.long_closure + 1)
                ),
            )
            for day in days
        ]
        return pd.DataFrame(rows, index=X.index, columns=columns, dtype=int)

    @classmethod
    def get_test_params(cls, parameter_set="default"):
        return [{}, {"exchange": "XLON"}]
