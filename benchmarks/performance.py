"""Measure calendar feature generation on ten years of hourly series."""

from time import perf_counter

import pandas as pd

from holicast import HolidayDistance


def main():
    index = pd.date_range("2015-01-01", "2025-01-01", inclusive="left", freq="h")
    frame = pd.DataFrame({"load": 0.0}, index=index)
    start = perf_counter()
    transformer = HolidayDistance()
    for _ in range(50):
        transformer.fit_transform(frame)
    print(f"50 series × {len(index):,} hours: {perf_counter() - start:.3f} seconds")


if __name__ == "__main__":
    main()
