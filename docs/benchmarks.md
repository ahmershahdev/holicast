---
description: Reproducible rolling forecasts on German and Turkish electricity data, synthetic simulations and scenario calibration.
---

# Benchmarks

The benchmark reports absolute error for holiday, near-holiday and ordinary dates separately. Compare seasonal naive, calendar-free and holiday-aware regression models on identical forecast origins. Forecast features and `forecast_category` use only announcements available at the forecast origin. Evaluation `category` uses the final confirmed dates, with windows around unresolved estimates marked `unverified`. Later confirmations affect evaluation labels alone.

Run `python -m benchmarks.run_all` to reproduce the three dataset backtests, SVG MAE figures, date-revision table and calibration table under `results/`. This command downloads the versioned data on first use.

Run the synthetic smoke benchmark with `python -m benchmarks.run --demo`. For real data, see the data page and use the same command with a local input series.

Synthetic results demonstrate that the pipeline runs. Empirical performance claims require real-data results and calendar vintage records.

## Synthetic run

Measured on the seeded daily demonstration, using seven-day horizons and expanding training windows. MAE is in synthetic load units.

| Model | Holiday (12) | Near holiday (119) | Normal (2,060) |
| --- | ---: | ---: | ---: |
| Seasonal naive | 10.584 | 5.944 | 4.543 |
| No holidays | 17.741 | 3.555 | 3.211 |
| sktime HolidayFeatures | 4.613 | 3.526 | 3.204 |
| HoliCast HolidayDistance | 4.897 | 3.584 | 3.205 |

HoliCast improves holiday MAE relative to the calendar-free regression, while sktime's baseline has lower MAE across all three groups. The simulation includes an abrupt holiday effect and no true distance effect, making the indicator particularly well suited to this data. The distance feature provides no observed gain in this experiment.

## Performance

Run `python -m benchmarks.performance`. Local Windows Python 3.12 runs transformed 50 series of 87,672 hourly observations each in 19.656 seconds and 8.189 seconds during the subsequent audit. The benchmark measures `HolidayDistance` feature generation and includes fit/transform overhead. Both runs met the preliminary 60-second local time budget.

## Real data

Run `python -m benchmarks.run --germany --output results/germany` to fetch the versioned German hourly load dataset, aggregate complete local days, choose the longest complete contiguous run from 2018 onward, and evaluate five fixed-date national holidays.

### Germany electricity load

The measured errors below are mean absolute errors in MW. There are only seven selected holiday observations in the test windows, so a larger backtest is needed to establish generalisation.

| Model | Holiday (7) | Near holiday (71) | Normal (559) |
| --- | ---: | ---: | ---: |
| Seasonal naive | 9,826 | 4,544 | 1,766 |
| No holidays | 17,942 | 4,389 | 3,154 |
| sktime HolidayFeatures | 5,067 | 4,497 | 3,162 |
| HoliCast HolidayDistance | 4,486 | 3,239 | 3,236 |

![Grouped MAE by model and date category for German electricity load](assets/germany-mae.svg)

The distance features improve the holiday and near-holiday error compared with the indicator baseline. Seasonal naive has the lowest normal-day MAE. This comparison includes fixed-date holidays only and cannot establish the value of uncertain lunar dates.

### Türkiye electricity market supply

Run `python -m benchmarks.run --turkey --output results/turkey`. This test uses the published version 1 aggregate market supply series and seven fixed national holidays. Errors are in the dataset's reported units.

| Model | Holiday (14) | Near holiday (179) | Normal (535) |
| --- | ---: | ---: | ---: |
| Seasonal naive | 2,960 | 1,248 | 1,365 |
| No holidays | 4,018 | 2,885 | 2,143 |
| sktime HolidayFeatures | 2,996 | 2,889 | 2,141 |
| HoliCast HolidayDistance | 2,969 | 2,891 | 2,144 |

![Grouped MAE by model and date category for Turkish electricity market supply](assets/turkey-mae.svg)

HoliCast improves holiday error relative to calendar-free regression but seasonal naive performs best in all three categories. This result illustrates the importance of short-term demand and supply dynamics when assessing holiday features.

```bash
python -m benchmarks.download
python -m benchmarks.prepare data/opsd-2020-10-06.csv data/germany.csv
python -m benchmarks.run --series data/germany.csv --calendar data/germany-calendar.csv
```

The series must have `timestamp` and `load` columns with complete daily observations. Restrict it to a complete contiguous date range. Calendar CSV columns are `day`, `name`, `status`, and `known_at`, with ISO dates. An optional `event_id` identifies the same event across revisions, including a date shift across New Year's Day. A calendar record is eligible only after its publication date. CLI output is scoped to the checkout’s `results/` directory. Results are saved to `results/predictions.csv` and `results/metrics.csv`.

## Scenario calibration

Run `python -m benchmarks.calibration`. In a seeded simulation with 1,000 independent three-date events, the true generating mixture and conditional Gaussian variance were known. Nominal 90% marginal intervals covered 89.8% of all candidate-window days and 84.8% of the actual holiday days. Conditional holiday coverage fell short of the nominal rate. Mean interval width was 31.58 synthetic load units, compared with 16.45 units for a confirmed-date Gaussian with the same conditional variance.

The simulation tests the behavior of the distribution mixture under controlled assumptions.

### Rolling empirical interval coverage

On both observed fixed-date datasets, `run_all` builds nominal 90% intervals from the empirical absolute errors of forecasts whose actual timestamps have already been observed. HoliCast achieved 50.0% holiday coverage (3 of 6) and 89.3% ordinary-day coverage in Germany, and 76.9% holiday coverage (10 of 13) and 89.2% ordinary-day coverage in Türkiye. The limited holiday counts and conditional undercoverage indicate that pooled historical residuals are insufficient to calibrate holiday intervals. Evaluation of uncertain-date forecasts on actual lunar-holiday load data remains future work.
