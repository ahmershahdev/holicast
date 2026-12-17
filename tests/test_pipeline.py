import pandas as pd
from sklearn.linear_model import Ridge
from sktime.forecasting.compose import ForecastingPipeline, make_reduction

from holicast import HolidayDistance


def test_forecasting_pipeline_with_future_holidays():
    index = pd.date_range("2024-10-01", periods=90, freq="D")
    X = pd.DataFrame({"placeholder": 0.0}, index=index)
    y = pd.Series(range(len(index)), index=index, dtype=float)
    estimator = ForecastingPipeline(
        [
            HolidayDistance(),
            make_reduction(Ridge(), window_length=7, strategy="recursive"),
        ]
    )
    estimator.fit(y.iloc[:80], X=X.iloc[:80], fh=list(range(1, 11)))
    forecast = estimator.predict(X=X.iloc[80:])
    assert forecast.index.equals(y.iloc[80:].index)
    assert forecast.notna().all()
