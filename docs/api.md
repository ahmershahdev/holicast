---
description: Parameters, output columns and behavior for the HoliCast calendar transformers and scenario forecaster.
---

# API reference

The estimators are checked against sktime's conformance suite. Two generic categorical checks create a RangeIndex, which cannot represent calendar dates. The suite uses the same exclusions declared by sktime's own HolidayFeatures and tests categorical data with a DatetimeIndex separately.

## HolidayDistance

`HolidayDistance(country="US", subdivision=None, window=7)` returns `holiday`, `days_since` and `days_until`. Distances beyond the window are encoded as `window + 1`.

Pass `records` and `cutoff` for a historical calendar vintage. A future publication is excluded even if it describes a date inside your forecast horizon.

## BridgeDays

`BridgeDays(country="US", subdivision=None, weekend=(5, 6))` identifies working days between two closed days. Weekdays follow Python's zero-based Monday convention.

Supply `records` and `cutoff` to calculate bridge days from a historical calendar vintage, including revisions published by that cutoff.

## RamadanPhase

`RamadanPhase(offset=0)` returns four binary columns using estimated Umm al-Qura dates. The offset shifts the calendar in local civil days.

## MarketClosure

`MarketClosure(exchange="XNYS", long_closure=2)` identifies closed days, shortened sessions and reopening after consecutive closed days.

## UncertainHoliday

`UncertainHoliday(estimated, cutoff, history, confirmed, confirmation_date)` returns an event probability. `DateRevision` records the estimate, confirmed date and when the confirmation became available. Future revisions are excluded. A confirmed date collapses the scenario weights to one.

## ScenarioForecaster

Wrap an sktime forecaster supporting `predict_proba` and exogenous data. `predict_proba(fh, scenarios)` returns a skpro mixture distribution.

## Partial pooling

`holicast.pooling.partial_pool(effects, strength=5)` shrinks group means toward a shared holiday mean using observed counts and a nonnegative pooling strength.
