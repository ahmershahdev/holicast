"""Rolling-origin benchmark using explicitly dated calendar observations."""

import argparse
import os
import tempfile
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from filelock import FileLock
from sklearn.linear_model import Ridge
from sktime.transformations.holiday import HolidayFeatures

from benchmarks.download import OPSD_SHA256, OPSD_URL, TURKEY_SHA256, TURKEY_URL, ensure_download
from benchmarks.paths import generated_path
from benchmarks.prepare import daily_load
from holicast import HolidayDistance
from holicast.calendars import CalendarDate, observations_as_of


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


def date_categories(distance):
    return np.where(
        distance["holiday"] == 1,
        "holiday",
        np.where(distance[["days_since", "days_until"]].min(axis=1) <= 7, "near_holiday", "normal"),
    )


def backtest(series, records, initial=365, horizon=7, step=7):
    if horizon != 7 or initial < 14 or step < 1:
        raise ValueError("Use a seven-day horizon, at least 14 training days and a positive step")
    if len(series) < initial + horizon:
        raise ValueError("Series is too short for the requested initial training window")
    index = series.index
    records = tuple(records)
    frame = pd.DataFrame(index=index, data={"placeholder": 0})
    last_publication = max(
        (record.known_at for record in records if record.known_at), default=date.min
    )
    final_records = observations_as_of(records, last_publication)
    confirmed = tuple(record for record in final_records if record.status == "confirmed")
    unresolved = tuple(record for record in final_records if record.status == "estimated")
    actual_distance = HolidayDistance(records=confirmed, cutoff=last_publication).fit_transform(
        frame
    )
    actual_categories = date_categories(actual_distance)
    if unresolved:
        unknown_distance = HolidayDistance(
            records=unresolved, cutoff=last_publication
        ).fit_transform(frame)
        actual_categories = np.where(
            (date_categories(unknown_distance) != "normal") & (actual_categories != "holiday"),
            "unverified",
            actual_categories,
        )
    base = pd.DataFrame(
        {
            "weekly_sin": np.sin(index.day_of_week * 2 * np.pi / 7),
            "weekly_cos": np.cos(index.day_of_week * 2 * np.pi / 7),
            "yearly_sin": np.sin(index.day_of_year * 2 * np.pi / 365.25),
            "yearly_cos": np.cos(index.day_of_year * 2 * np.pi / 365.25),
        },
        index=index,
    )
    outputs = []
    for origin in range(initial, len(series) - horizon + 1, step):
        cutoff = index[origin - 1].date()
        train, future = slice(0, origin), slice(origin, origin + horizon)
        available = observations_as_of(records, cutoff)
        distance = HolidayDistance(records=records, cutoff=cutoff).fit_transform(
            frame.iloc[: origin + horizon]
        )
        calendar = {item.day: item.name for item in available}
        baseline = HolidayFeatures(
            calendar=calendar, return_indicator=True, return_dummies=False
        ).fit_transform(frame.iloc[: origin + horizon])
        forecast_categories = date_categories(distance.iloc[future])
        predictions = {"seasonal_naive": series.iloc[origin - 7 : origin].to_numpy()}
        for name, features in [
            ("no_holidays", base),
            ("sktime", base.join(baseline)),
            ("holicast", base.join(distance)),
        ]:
            model = Ridge(alpha=1).fit(features.iloc[train], series.iloc[train])
            predictions[name] = model.predict(features.iloc[future])
        for name, prediction in predictions.items():
            actual = series.iloc[future].to_numpy()
            outputs.append(
                pd.DataFrame(
                    {
                        "origin": cutoff,
                        "timestamp": index[future],
                        "model": name,
                        "category": actual_categories[future],
                        "forecast_category": forecast_categories,
                        "actual": actual,
                        "prediction": prediction,
                        "absolute_error": abs(actual - prediction),
                    }
                )
            )
    return pd.concat(outputs, ignore_index=True)


def write_results(predictions, output):
    output = generated_path(output, "results")
    prediction_path = generated_path(output / "predictions.csv", "results", file=True)
    metrics_path = generated_path(output / "metrics.csv", "results", file=True)
    lock_path = generated_path(output / ".results.lock", "results", file=True)
    metrics = predictions.groupby(["model", "category"])["absolute_error"].agg(["mean", "count"])
    output.mkdir(parents=True, exist_ok=True)
    with FileLock(str(lock_path), timeout=60):
        with tempfile.TemporaryDirectory(dir=output) as temporary:
            staged = Path(temporary)
            predictions.to_csv(staged / "predictions.csv", index=False)
            metrics.to_csv(staged / "metrics.csv")
            os.replace(staged / "predictions.csv", prediction_path)
            os.replace(staged / "metrics.csv", metrics_path)
    return metrics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--germany", action="store_true", help="Use the versioned OPSD load data")
    parser.add_argument("--turkey", action="store_true", help="Use observed Turkish market supply")
    parser.add_argument("--series", type=Path)
    parser.add_argument("--calendar", type=Path)
    parser.add_argument("--output", type=Path, default=Path("results"))
    args = parser.parse_args()
    try:
        output = generated_path(args.output, "results")
    except ValueError as error:
        parser.error(str(error))
    if args.demo:
        series, records = demo_data()
    elif args.germany:
        series, records = germany_data(Path("data/opsd-2020-10-06.csv"))
    elif args.turkey:
        series, records = turkey_data(Path("data/turkey-v1.csv"))
    elif args.series and args.calendar:
        series, records = read_series(args.series), read_records(args.calendar)
    else:
        parser.error("Provide --demo, --germany, --turkey or both --series and --calendar")
    predictions = backtest(series, records)
    metrics = write_results(predictions, output)
    print(metrics.to_string())


if __name__ == "__main__":
    main()
