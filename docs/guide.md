---
description: Install HoliCast, transform time series and build weighted holiday forecast scenarios.
---

# Getting started

Install the [v0.1.0 development preview](https://github.com/ahmershahdev/holicast/releases/tag/v0.1.0) in a Python environment.

```bash
python -m pip install https://github.com/ahmershahdev/holicast/releases/download/v0.1.0/holicast-0.1.0-py3-none-any.whl
```

For development from a cloned checkout, use `python -m pip install -e ".[dev]"`.

## Transform your time series

```python
import pandas as pd
from holicast import HolidayDistance, RamadanPhase

index = pd.date_range("2025-03-01", periods=45, freq="D")
X = pd.DataFrame(index=index, data={"load": 0.0})
distance = HolidayDistance(country="PK", window=7).fit_transform(X)
phase = RamadanPhase().fit_transform(X)
features = pd.concat([distance, phase], axis=1)
```

Use a timezone-aware index in the event's local timezone for hourly series. Distances use local calendar days.

Ramadan phases use the supported date range of `hijridate`. Local observations may differ from the estimated calendar.

## Forecast with scenarios

Use `UncertainHoliday` with an estimated date, an explicit cutoff and dated observations. Its `scenario_features` method returns weighted future exogenous feature frames. Fit a probabilistic sktime forecaster with matching historical exogenous columns, then pass those scenarios to `ScenarioForecaster.predict_proba`.

## Reproducibility

Run `python -m pytest` and `mkdocs build --strict` from the repository root.
