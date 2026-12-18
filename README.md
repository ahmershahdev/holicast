<div align="center">
  <img src="docs/assets/mark.svg" alt="HoliCast logo" width="96" height="96">
  <h1>HoliCast</h1>
  <p><strong>Forecast the dates that move.</strong></p>
  <p>Calendar-aware time series features for moving holidays, long observances and uncertain dates.</p>
  <p>
    <a href="https://github.com/ahmershahdev/holicast/actions/workflows/ci.yml"><img src="https://github.com/ahmershahdev/holicast/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI status"></a>
    <img src="https://img.shields.io/badge/Python-3.11%E2%80%933.14-316B88" alt="Python 3.11–3.14">
    <a href="LICENSE"><img src="https://img.shields.io/badge/License-BSD--3--Clause-173B31" alt="BSD-3-Clause license"></a>
  </p>
  <p><a href="https://holicast.ahmershah.dev/">Documentation</a> · <a href="https://github.com/ahmershahdev/holicast/releases">Releases</a> · <a href="https://github.com/ahmershahdev/holicast/wiki">Project wiki</a> · <a href="docs/benchmarks.md">Benchmarks</a> · <a href="docs/roadmap.md">Roadmap</a></p>
</div>

## Source mirrors

[GitLab](https://gitlab.com/ahmershahdev/holicast) · [Codeberg](https://codeberg.org/ahmershahdev/holicast) · [Bitbucket](https://bitbucket.org/ahmershahdev/holicast)

These repositories preserve the GitHub source history and v0.1.0 tag. GitHub is the canonical source and release archive.

## Overview

HoliCast adds reusable, sktime-compatible holiday features to existing forecasting models. Ramadan changes demand over a month, Eid can shift with local moon sightings, and market holidays can close an exchange for several consecutive days. Forecasting around these events requires features for periods and the information available at each forecast origin.

This open-source research project supports the European Summer of Code portfolio. It includes point-in-time calendar observations, stable feature columns, uncertainty scenarios and reproducible evaluation. The library is in development preview and can be installed from source.

## Features

| Component | Purpose |
| --- | --- |
| `HolidayDistance` | Distance to previous and upcoming holidays with a bounded window. |
| `BridgeDays` | Working days between holidays and weekends. |
| `RamadanPhase` | Features for the start, middle, last ten days and Eid. |
| `MarketClosure` | Exchange closures, shortened sessions and reopening days. |
| `UncertainHoliday` | Candidate dates and probabilities from historical revisions known at the forecast cutoff. |
| `ScenarioForecaster` | Weighted skpro mixture of scenario-conditional forecasts. |
| `partial_pool` | Shrink sparse holiday effects toward a shared group mean. |

Feature columns stay fixed across fit and transform. Historical evaluation accepts dated calendar records to prevent future confirmations from leaking into features.

## Getting started

Install the [v0.1.0 development preview](https://github.com/ahmershahdev/holicast/releases/tag/v0.1.0) directly from GitHub.

```bash
python -m pip install https://github.com/ahmershahdev/holicast/releases/download/v0.1.0/holicast-0.1.0-py3-none-any.whl
```

For development and reproducible benchmarks, clone the repository and install the locked dependencies.

```bash
git clone https://github.com/ahmershahdev/holicast.git
cd holicast
uv sync --locked --extra dev
```

Alternatively, install from the checkout with `python -m pip install -e ".[dev]"`.

```python
import pandas as pd
from holicast import HolidayDistance, RamadanPhase

X = pd.DataFrame(
    {"load": 0.0},
    index=pd.date_range("2025-03-01", periods=45, freq="D"),
)
distances = HolidayDistance(country="PK", window=7).fit_transform(X)
phases = RamadanPhase().fit_transform(X)
```

Use a datetime or period index, with a local timezone for hourly data. For historical runs, supply calendar observations and a forecast cutoff. See the [getting-started guide](docs/guide.md) and [API reference](docs/api.md).

## Architecture

```mermaid
flowchart LR
    A["Calendar sources<br/>holidays · hijridate · exchange calendars"] --> B["Calendar observations<br/>known at cutoff"]
    B --> C["Stable sktime<br/>feature transformers"]
    B --> D["Weighted holiday<br/>date scenarios"]
    E["Historical time series"] --> F["Existing sktime forecaster"]
    C --> F
    D --> F
    F --> G["Point forecast or<br/>skpro predictive mixture"]
    G --> H["Rolling evaluation<br/>metrics and calibration"]
```

### Date uncertainty

```mermaid
sequenceDiagram
    participant O as Forecast origin
    participant C as Calendar
    participant M as Forecaster
    participant P as Predictive mixture
    O->>C: Select observations known at cutoff
    C-->>O: Candidate dates and weights
    loop Each candidate date
        O->>M: Scenario-specific features
        M-->>P: Conditional predictive distribution
    end
    P-->>O: Weighted probabilistic forecast
```

### Logical data model

These entities describe Python records and generated benchmark tables. HoliCast uses local files and in-memory objects.

```mermaid
erDiagram
    HOLIDAY_EVENT ||--o{ CALENDAR_DATE : has_observations
    HOLIDAY_EVENT ||--o{ DATE_REVISION : has_revisions
    HOLIDAY_EVENT ||--o{ SCENARIO : has_candidates
    FORECAST_ORIGIN ||--o{ PREDICTION : produces
    HOLIDAY_EVENT {
        string event_id
        string name
    }
    CALENDAR_DATE {
        date day
        string status
        date known_at
    }
    DATE_REVISION {
        date estimated
        date confirmed
        date known_at
    }
    SCENARIO {
        date day
        float weight
    }
    FORECAST_ORIGIN {
        date cutoff
    }
    PREDICTION {
        date timestamp
        string model
        float actual
        float prediction
    }
```

## Benchmarks

```bash
uv run python -m benchmarks.run --demo
uv run python -m benchmarks.run_all
uv run python -m benchmarks.performance
```

The full command downloads versioned, checksum-verified data to `data/` and writes reproducible outputs to `results/`. Experiments compare seasonal naive, calendar-free regression, sktime HolidayFeatures and HoliCast HolidayDistance on German electricity load, Turkish electricity supply and a seeded synthetic series.

<div align="center">
  <img src="docs/assets/germany-mae.svg" alt="German electricity load mean absolute error by model and holiday category" width="720">
</div>

The German backtest shows lower holiday and near-holiday error for HoliCast than the indicator baseline. Seasonal naive performs best on normal German days and across the Turkish evaluation categories. See the [benchmark report](docs/benchmarks.md) for sample sizes, calibration and limitations and [data sources](docs/data.md) for licences and publication dates.

## Technology stack

| Area | Technologies |
| --- | --- |
| Forecasting | Python, sktime, skpro, scikit-base, scikit-learn, statsmodels |
| Calendars and data | pandas, NumPy, holidays, hijridate, exchange-calendars |
| Reproducibility | uv, Hatchling, SHA-256, filelock |
| Testing | pytest, Hypothesis, Ruff, mypy, Node.js test runner |
| Documentation | MkDocs, semantic HTML, CSS, SVG, service worker |
| Delivery | GitHub Actions, Cloudflare Workers, Netlify edge functions |

## Development workflow

```bash
uv run ruff check .
uv run mypy holicast benchmarks
uv run python -m pytest --cov=holicast
node --test tests/edge-security.test.mjs
uv run python scripts/build_site.py
uv build
```

Run the five-user Playwright smoke and stress audit with Docker Desktop or Docker Engine and Compose running.

```bash
uv run python scripts/browser_audit.py
```

The private HTTPS test deployment checks all documentation routes at five viewport widths, keyboard navigation, offline recovery, security headers, Brotli and gzip, and the locally emulated rate limit. It removes its test containers, network and certificate volume on exit.

```mermaid
flowchart LR
    A["Feature branch"] --> B["Local lint, types and tests"]
    B --> C["Pull request"]
    C --> D["Python 3.11–3.14 CI<br/>edge tests · package build"]
    D --> E["Review and squash merge"]
    E --> F["Protected main"]
    F --> G["Documentation build"]
    F --> H["Manual trusted<br/>PyPI publishing"]
```

Follow [AGENTS.md](AGENTS.md) for repository conventions. Test changes offline with small fixtures. The [security model](docs/security.md) explains CSP nonces, rate limiting, cache invalidation and fallback navigation.

## Documentation experience

<table align="center">
  <tr>
    <td align="center" width="50%"><img src="docs/assets/desktop-preview.png" alt="Desktop documentation homepage" width="420"><br><strong>Desktop</strong></td>
    <td align="center" width="50%"><img src="docs/assets/mobile-preview.png" alt="Mobile documentation homepage" width="150"><br><strong>Mobile</strong></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="docs/assets/404-preview.png" alt="Custom page not found screen" width="420"><br><strong>404 recovery</strong></td>
    <td align="center" width="50%"><img src="docs/assets/offline-preview.png" alt="Offline connection recovery screen" width="420"><br><strong>Offline recovery</strong></td>
  </tr>
</table>

The custom MkDocs theme supports responsive layouts, structured metadata and connection recovery after an initial successful online visit. View the [walkthrough](docs/assets/walkthrough.mp4) and the [project portfolio](docs/portfolio.md).

[Portfolio project](https://ahmershah.dev/projects/holicast) · [Narrated walkthrough (1:16)](https://ahmershah.dev/projects/holicast/walkthrough-720.mp4) · [Case study](https://ahmershah.dev/blogs/holicast-case-study-calendar-aware-forecasting) · [Technical article](https://ahmershah.dev/blogs/a-holiday-date-is-not-enough-for-a-forecast)

## Roadmap

| Milestone | Target | Status |
| --- | --- | --- |
| M1 · Stable calendar transformers | 2027-02-17 | Implemented |
| M2 · Open-data benchmarks | 2027-03-14 | Implemented |
| M3 · Uncertain holiday dates | 2027-04-11 | Implemented |
| M4 · Shared effects and markets | 2027-05-09 | Implemented |
| M5 · Documentation and release | 2027-05-30 | v0.1.0 preview released |

See the [detailed roadmap](docs/roadmap.md). The repository is being archived at the v0.1.0 development preview. The stable v1.0.0 release and PyPI trusted publishing remain unfinished. The documentation is available at [holicast.ahmershah.dev](https://holicast.ahmershah.dev/).

## License and maintainer

HoliCast is distributed under the [BSD-3-Clause license](LICENSE). Use [CITATION.cff](CITATION.cff) to cite the project.

Maintained by [Ahmer Shah](https://ahmershah.dev) · [support@ahmershah.dev](mailto:support@ahmershah.dev).
