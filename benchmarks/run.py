"""Rolling-origin benchmark using explicitly dated calendar observations."""

from datetime import date

import numpy as np
import pandas as pd

from benchmarks.download import OPSD_SHA256, OPSD_URL, TURKEY_SHA256, TURKEY_URL, ensure_download
from benchmarks.prepare import daily_load
from holicast import HolidayDistance
from holicast.calendars import CalendarDate


def demo_data():
    index = pd.date_range("2018-01-01", "2024-12-31", freq="D")
    records = tuple(
        CalendarDate(date(year, month, day), name, "confirmed", date(2017, 1, 1))
        for year in range(2018, 2025)
        for month, day, name in [(1, 1, "New Year"), (12, 25, "Christmas")]
    )
    frame = pd.DataFrame({"placeholder": 0.0}, index=index)
    distance = HolidayDistance(records=records, cutoff=date(2017, 1, 1)).fit_transform(frame)
    random = np.random.default_rng(17)
    values = 100 + 9 * np.sin(index.day_of_week * 2 * np.pi / 7) - 18 * distance["holiday"]
    values += random.normal(0, 4, len(index))
    return pd.Series(values, index=index, name="load"), records


def read_series(path):
    frame = pd.read_csv(path, parse_dates=["timestamp"])
    series = frame.set_index("timestamp")["load"].sort_index().astype(float)
    if not series.index.is_unique or series.isna().any():
        raise ValueError("Input must contain unique timestamps and no missing load values")
    if pd.infer_freq(series.index) != "D":
        raise ValueError("Provide a regular daily series")
    return series


def read_records(path):
    records = pd.read_csv(path, dtype={"event_id": "string"})
    return tuple(
        CalendarDate(
            date.fromisoformat(row.day),
            row.name,
            row.status,
            date.fromisoformat(row.known_at),
            str(row.event_id) if hasattr(row, "event_id") and pd.notna(row.event_id) else None,
        )
        for row in records.itertuples(index=False)
    )


def germany_data(path):
    """Use the national fixed holidays documented in the 2017 DAAD guide."""
    ensure_download(OPSD_URL, path, OPSD_SHA256)
    timestamp = "utc_timestamp"
    load = "DE_load_actual_entsoe_transparency"
    frame = pd.read_csv(path, usecols=[timestamp, load])
    series = daily_load(frame, timestamp, load, "Europe/Berlin").loc["2018":].dropna()
    runs = series.index.to_series().diff().ne(pd.Timedelta(days=1)).cumsum()
    longest = runs.value_counts().idxmax()
    series = series[runs == longest]
    fixed = [
        (1, 1, "New Year"),
        (5, 1, "Labour Day"),
        (10, 3, "German Unity Day"),
        (12, 25, "Christmas"),
        (12, 26, "Second Christmas Day"),
    ]
    records = tuple(
        CalendarDate(date(year, month, day), name, "confirmed", date(2017, 12, 31))
        for year in range(series.index.min().year, series.index.max().year + 2)
        for month, day, name in fixed
    )
    return series, records


def turkey_data(path):
    """Read observed total electricity market supply in the versioned Turkish dataset."""
    ensure_download(TURKEY_URL, path, TURKEY_SHA256)
    frame = pd.read_csv(path, usecols=["Datetime", "total"])
    frame["Datetime"] = pd.to_datetime(frame["Datetime"], format="%Y-%m-%d %H:%M:%S")
    frame = frame.loc[frame["Datetime"] >= "2018-01-01"].copy()
    frame["Datetime"] = frame["Datetime"].dt.tz_localize("Europe/Istanbul").dt.tz_convert("UTC")
    series = daily_load(frame, "Datetime", "total", "Europe/Istanbul").dropna()
    runs = series.index.to_series().diff().ne(pd.Timedelta(days=1)).cumsum()
    series = series[runs == runs.value_counts().idxmax()]
    fixed = [
        (1, 1, "New Year"),
        (4, 23, "National Sovereignty and Children's Day"),
        (5, 1, "Labour Day"),
        (5, 19, "Youth and Sports Day"),
        (7, 15, "Democracy and National Unity Day"),
        (8, 30, "Victory Day"),
        (10, 29, "Republic Day"),
    ]
    records = tuple(
        CalendarDate(date(year, month, day), name, "confirmed", date(2017, 12, 31))
        for year in range(series.index.min().year, series.index.max().year + 2)
        for month, day, name in fixed
    )
    return series, records
