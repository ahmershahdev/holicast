import pandas as pd

from benchmarks.calibration import rolling_coverage
from benchmarks.eid_revisions import revision_table


def test_rolling_coverage_uses_observed_errors_only():
    predictions = pd.DataFrame(
        {
            "model": ["example"] * 3,
            "origin": [
                pd.Timestamp(day).date() for day in ["2024-01-01", "2024-01-02", "2024-01-03"]
            ],
            "timestamp": pd.to_datetime(["2024-01-02", "2024-01-03", "2024-01-04"]),
            "category": ["holiday"] * 3,
            "absolute_error": [1.0, 100.0, 10.0],
        }
    )
    result = rolling_coverage(predictions, min_samples=1)
    assert result.loc[("example", "holiday"), "count"] == 2
    assert result.loc[("example", "holiday"), "coverage"] == 0.5


def test_country_revision_histories():
    table = revision_table()
    assert table.groupby("country").size().to_dict() == {"BD": 8, "PK": 8}
    assert table["difference_days"].between(-1, 1).all()
    assert (table["known_at"] <= table["confirmed"]).all()
