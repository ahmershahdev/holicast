# HoliCast roadmap

GitHub milestones use the same names and dates. A milestone is done when every item is ticked, CI is green on `main`
and the README describes what now works.

## M1 MVP: transformers with stable columns

Target: 2027-02-17. Three transformers that pass sktime's checks and work inside a forecasting pipeline.

- [x] Package skeleton, CI on supported Python versions, Ruff, mypy, coverage
- [ ] Calendar adapter with confirmed and estimated status
- [ ] `HolidayDistance`, `BridgeDays` and `RamadanPhase`, passing `check_estimator`
- [ ] Columns fixed at fit time, with a regression test for a horizon holding different holidays
- [ ] Correct behaviour for daily and hourly data and for time zones
- [ ] Notebook: one load series with and without the features, compared with sktime's `HolidayFeatures`

## M2 Benchmark on open data

Target: 2027-03-14. An honest answer to: do these features help, and where?

- [ ] Choose the data: open European electricity load, plus one series from a Muslim-majority country; record licences in `docs/data.md`
- [ ] Rolling backtests that only use what was known at each date
- [ ] Baselines: seasonal naive, no holidays, sktime's own holiday transformers
- [ ] Report error on holidays, near holidays and on normal days separately
- [ ] One command that reproduces every table and figure
- [ ] Publish cases where the features do not help

## M3 Uncertain dates

Target: 2027-04-11. Forecasts that know a holiday may move.

- [ ] Measure past differences between estimated and confirmed Eid dates per country
- [ ] `UncertainHoliday`: candidate dates with weights learned from that history
- [ ] Scenario wrapper that returns a probabilistic forecast through skpro
- [ ] Check calibration: do 90% intervals cover 90% of holiday days?
- [ ] Re-forecast when a date is confirmed, and show how the interval narrows

## M4 Shared effects and markets

Target: 2027-05-09. Estimate holidays that have little history.

- [ ] Partial pooling of holiday effects across years and countries
- [ ] `MarketClosure` features for exchange calendars, including half days and days after a long closure
- [ ] Property-based tests for calendars and windows
- [ ] Speed: ten years of hourly data for 50 series within a recorded time budget

## M5 Documentation and release

Target: 2027-05-30. Installable, documented, citable.

- [ ] MkDocs site with a guide, API reference and the benchmark report
- [ ] Publish to PyPI with trusted publishing
- [ ] Draft an upstream proposal for the part that fits sktime; the owner decides whether to send it
- [ ] Screenshots, walkthrough video, portfolio page
- [ ] Tagged release v1.0.0 with a citation file
