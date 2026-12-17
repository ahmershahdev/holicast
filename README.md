# HoliCast

Forecasting around holidays whose dates move every year or are not confirmed yet. HoliCast adds sktime-compatible
transformers for Ramadan, lunar Eids, bridge days and market closures, and a benchmark that shows when they help.

## The problem

Holiday features usually say whether a date is a holiday. That is not enough for Ramadan, which changes demand for a
month, or for Eid, whose date can shift by a day until the moon is sighted. A model trained on one confirmed date gives
confident forecasts for a day that may move.

## What makes it different

- Date uncertainty is an input: an estimated Eid becomes weighted candidate dates whose conditional forecasts form a predictive mixture
- Ramadan is modelled as a period with phases (start, middle, last ten days, Eid) that move through the solar year
- A partial-pooling utility shrinks sparse holiday effect estimates toward a shared mean across countries
- Columns are fixed at fit time, so a forecast horizon with different holidays never changes the feature set
- Reproducible benchmarks report where calendar features improve forecast error and where they do not

## Status

Development preview. The calendar transformers, scenario utilities and rolling benchmark are implemented. Empirical validation and release tasks are tracked in [docs/roadmap.md](docs/roadmap.md).

## Quick start

Contributors can install the locked development dependencies with `uv sync --locked --extra dev`.

```bash
pip install -e ".[dev]"
python -m pytest
python -m benchmarks.run --demo
python -m benchmarks.run_all
python scripts/build_site.py
node --test tests/edge-security.test.mjs
```

```python
import pandas as pd
from holicast import HolidayDistance, RamadanPhase

X = pd.DataFrame({"load": 0.0}, index=pd.date_range("2025-03-01", periods=45, freq="D"))
features = HolidayDistance(country="PK", window=7).fit_transform(X)
phases = RamadanPhase().fit_transform(X)
```

`X` is a pandas time series with a datetime or period index. Use a local timezone for hourly data. For historical evaluation, supply dated calendar observations and a cutoff.

The reproducible benchmark covers German electricity load, Turkish electricity market supply and a seeded demonstration. Results include cases where seasonal naive or sktime's baseline performs better. See the [benchmark report](docs/benchmarks.md) for metrics and limitations.

| Milestone | Target | Result |
|---|---|---|
| M1 MVP: transformers with stable columns | 2027-02-17 | Three transformers that pass sktime's checks and work inside a forecasting pipeline. |
| M2 Benchmark on open data | 2027-03-14 | An honest answer to: do these features help, and where? |
| M3 Uncertain dates | 2027-04-11 | Forecasts that know a holiday may move. |
| M4 Shared effects and markets | 2027-05-09 | Estimate holidays that have little history. |
| M5 Documentation and release | 2027-05-30 | Installable, documented, citable. |

## Stack

Python, sktime, skpro, scikit-base, pandas, `holidays`, statsmodels, pytest, Hypothesis, MkDocs, GitHub Actions.

## Out of scope

A new forecasting model family, deep learning, a hosted service.

## License

BSD-3-Clause.

## Maintainer

Ahmer Shah · [Website](https://ahmershah.dev) · [support@ahmershah.dreaas](mailto:support@ahmershah.dreaas)

Configured documentation domain is [holicast.ahmershah.dev](https://holicast.ahmershah.dev). The site can be built and previewed locally before its production deployment.

The Netlify delivery configuration includes per-response CSP nonces, managed request rate limiting, and immutable content-hashed presentation assets. See the [security model](docs/security.md) for local verification and deployment requirements.

[Project portfolio](docs/portfolio.md) · [Desktop documentation preview](docs/assets/desktop-preview.png) · [Mobile preview](docs/assets/mobile-preview.png) · [Walkthrough](docs/assets/walkthrough.mp4)
