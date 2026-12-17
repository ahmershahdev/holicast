"""Convert hourly data to a complete run of daily observed load."""

import argparse
from pathlib import Path

import pandas as pd

from benchmarks.paths import generated_path


def daily_load(frame, timestamp, value, timezone):
    timestamps = pd.to_datetime(frame[timestamp], utc=True)
    observed = pd.Series(
        pd.to_numeric(frame[value], errors="coerce").to_numpy(),
        index=pd.DatetimeIndex(timestamps).tz_convert(timezone),
    )
    if not observed.index.is_unique:
        raise ValueError("Hourly timestamps must be unique")
    observed = observed.sort_index().asfreq("h")
    daily = observed.resample("D").mean()
    counts = observed.resample("D").count()
    expected = ((daily.index + pd.DateOffset(days=1)) - daily.index) / pd.Timedelta(hours=1)
    daily = daily.where(counts == expected)
    daily.index = daily.index.tz_localize(None)
    daily.name = "load"
    daily.index.name = "timestamp"
    return daily


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--timestamp", default="utc_timestamp")
    parser.add_argument("--value", default="DE_load_actual_entsoe_transparency")
    parser.add_argument("--timezone", default="Europe/Berlin")
    args = parser.parse_args()
    try:
        output = generated_path(args.output, "data", file=True)
    except ValueError as error:
        parser.error(str(error))
    frame = pd.read_csv(args.source, usecols=[args.timestamp, args.value])
    daily = daily_load(frame, args.timestamp, args.value, args.timezone)
    output.parent.mkdir(parents=True, exist_ok=True)
    daily.to_csv(output)


if __name__ == "__main__":
    main()
