# HoliCast

Forecasting around holidays whose dates move every year or are not confirmed yet. HoliCast adds sktime-compatible
transformers for Ramadan, lunar Eids, bridge days and market closures, and a benchmark that shows when they help.

## The problem

Holiday features usually say whether a date is a holiday. That is not enough for Ramadan, which changes demand for a
month, or for Eid, whose date can shift by a day until the moon is sighted. A model trained on one confirmed date gives
confident forecasts for a day that may move.

## What makes it different

- Date uncertainty is an input: an estimated Eid becomes a set of weighted candidate dates, and the forecast interval widens to match
- Ramadan is modelled as a period with phases (start, middle, last ten days, Eid) that move through the solar year
- Holiday effects are shared between years and countries, so a holiday seen three times can still be estimated
- Columns are fixed at fit time, so a forecast horizon with different holidays never changes the feature set
- Every claim is backed by a benchmark anyone can run again

## Status

Planning. No code yet. The tasks for each milestone are in [docs/roadmap.md](docs/roadmap.md).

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
