---
description: HoliCast research milestones, implementation and reproducible evaluation tasks, documentation and release status.
---

# HoliCast roadmap

GitHub milestones use the same names and dates. A milestone is done when every item is ticked, CI is green on `main`
and the README describes what now works.

## M1 MVP: transformers with stable columns

Target: 2027-02-17. Three transformers that pass sktime's checks and work inside a forecasting pipeline.

- [x] Package skeleton, CI on supported Python versions, Ruff, mypy, coverage
- [x] Calendar adapter with confirmed and estimated status
- [x] `HolidayDistance`, `BridgeDays` and `RamadanPhase`, passing `check_estimator`
- [x] Columns fixed at fit time, with a regression test for a horizon holding different holidays
- [x] Correct behaviour for daily and hourly data and for time zones
- [x] Notebook: one load series with and without the features, compared with sktime's `HolidayFeatures`

## M2 Benchmark on open data

Target: 2027-03-14. An honest answer to: do these features help, and where?

- [x] Choose the data: open European electricity load, plus one series from a Muslim-majority country; record licences in `docs/data.md`
- [x] Rolling backtests that only use what was known at each date
- [x] Baselines: seasonal naive, no holidays, sktime's own holiday transformers
- [x] Report error on holidays, near holidays and on normal days separately
- [x] One command that reproduces every table and figure
- [x] Publish cases where the features do not help

## M3 Uncertain dates

Target: 2027-04-11. Forecasts that know a holiday may move.

- [x] Measure past differences between estimated and confirmed Eid dates per country (Pakistan and Bangladesh exploratory series)
- [x] `UncertainHoliday`: candidate dates with weights learned from that history
- [x] Scenario wrapper that returns a probabilistic forecast through skpro
- [x] Check calibration: do 90% intervals cover 90% of holiday days? (simulation and fixed-date empirical results report undercoverage)
- [x] Re-forecast when a date is confirmed, and show how the interval narrows

## M4 Shared effects and markets

Target: 2027-05-09. Estimate holidays that have little history.

- [x] Partial pooling of holiday effects across years and countries
- [x] `MarketClosure` features for exchange calendars, including half days and days after a long closure
- [x] Property-based tests for calendars and windows
- [x] Speed: ten years of hourly data for 50 series within a recorded time budget

## M5 Documentation and release

Target: 2027-05-30. Installable, documented, citable.

- [x] MkDocs site with a guide, API reference and the benchmark report
- [ ] Publish to PyPI with trusted publishing
- [x] [Draft an upstream proposal](upstream-proposal.md) for the part that fits sktime; the owner decides whether to send it
- [x] Screenshots, narrated walkthrough, portfolio page, technical article and case study
- [x] Repository handbook, architecture and workflow diagrams, custom error and offline pages
- [x] Automated browser, accessibility, smoke and concurrent stress testing
- [x] [Development preview v0.1.0](https://github.com/ahmershahdev/holicast/releases/tag/v0.1.0) with wheel, source archive and checksums
- [x] Source mirrors on GitLab, Codeberg and Bitbucket
- [ ] Tagged release v1.0.0 with a citation file

The project is archived at v0.1.0 development preview. Remaining milestones describe unfinished work.
