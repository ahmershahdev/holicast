from datetime import date

import pandas as pd
import pytest

from benchmarks.run import backtest, demo_data
from holicast.calendars import CalendarDate


def test_benchmark_forecast_origins():
    series, calendar = demo_data()
    result = backtest(series.iloc[:390], calendar)
    assert len(result) > 0
    assert (result["timestamp"].dt.date > result["origin"]).all()
    assert result["absolute_error"].ge(0).all()
    assert set(result["model"]) == {"seasonal_naive", "no_holidays", "sktime", "holicast"}


def test_future_confirmation_changes_labels_without_changing_predictions():
    index = pd.date_range("2025-01-01", periods=21, freq="D")
    series = pd.Series(range(len(index)), index=index, dtype=float)
    estimate = CalendarDate(date(2025, 1, 15), "Event", "estimated", date(2025, 1, 1))
    confirmed = CalendarDate(date(2025, 1, 18), "Event", "confirmed", date(2025, 1, 17))
    before = backtest(series, (estimate,), initial=14)
    after = backtest(series, (estimate, confirmed), initial=14)
    pd.testing.assert_series_equal(before["prediction"], after["prediction"])
    assert after.loc[after["timestamp"] == "2025-01-15", "forecast_category"].eq("holiday").all()
    assert after.loc[after["timestamp"] == "2025-01-18", "category"].eq("holiday").all()
    assert before.loc[before["timestamp"] == "2025-01-18", "category"].eq("unverified").all()


def test_confirmed_holiday_remains_identifiable_near_unresolved_event():
    index = pd.date_range("2025-01-01", periods=21, freq="D")
    series = pd.Series(range(len(index)), index=index, dtype=float)
    records = (
        CalendarDate(date(2025, 1, 15), "Estimated", "estimated", date(2025, 1, 1)),
        CalendarDate(date(2025, 1, 18), "Confirmed", "confirmed", date(2025, 1, 1)),
    )
    result = backtest(series, records, initial=14)
    holiday = result.loc[result["timestamp"] == "2025-01-18", "category"]
    assert len(holiday) == 4 and holiday.eq("holiday").all()


def test_benchmark_cli_rejects_output_outside_results(tmp_path, monkeypatch):
    from benchmarks.run import main

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("sys.argv", ["run", "--demo", "--output", "../outside"])
    monkeypatch.setattr("benchmarks.run.demo_data", lambda: pytest.fail("Forecast invoked"))
    with pytest.raises(SystemExit, match="2"):
        main()


def test_results_writer_scopes_and_publishes_files(tmp_path, monkeypatch):
    from pathlib import Path

    from benchmarks.run import write_results

    monkeypatch.chdir(tmp_path)
    predictions = pd.DataFrame(
        {"model": ["example"], "category": ["holiday"], "absolute_error": [1.0]}
    )
    with pytest.raises(ValueError, match="Output must be inside"):
        write_results(predictions, Path("../outside"))
    write_results(predictions, Path("results/demo"))
    assert (tmp_path / "results/demo/predictions.csv").is_file()
    assert (tmp_path / "results/demo/metrics.csv").is_file()
