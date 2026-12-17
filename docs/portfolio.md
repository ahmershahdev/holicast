---
description: HoliCast research project, technical decisions, reproducible evaluation and documentation walkthrough.
---

# HoliCast project portfolio

HoliCast is an open-source Python project by Ahmer Shah for calendar-aware forecasting research. Its focus is date uncertainty, long observances and holiday effects in time series.

## Engineering

The library implements sktime-compatible feature transformers, point-in-time calendar records, a skpro scenario mixture, and a partial-pooling utility. Fixed output columns are tested across different forecast horizons. Local-time tests cover hourly features, and the performance case covers 50 ten-year hourly series.

## Evaluation

The reproducible benchmark compares HoliCast with seasonal naive, calendar-free regression and sktime's holiday features on German electricity load and Turkish market supply. The [report](benchmarks.md) includes results and limitations. The scenario calibration simulation and Pakistan and Bangladesh announcement comparisons document additional uncertainty research.

## Documentation walkthrough

[Watch the 20-second documentation walkthrough](assets/walkthrough.mp4). The sequence visits the overview, installation guide, API reference and benchmark report. The walkthrough has no spoken audio.

![Desktop documentation homepage](assets/desktop-preview.png)

![Mobile documentation homepage](assets/mobile-preview.png)

![Custom page not found screen](assets/404-preview.png)

![Offline connection recovery screen](assets/offline-preview.png)

## Maintainer

[Ahmer Shah](https://ahmershah.dev) · [Email](mailto:support@ahmershah.dev) · [Source code](https://github.com/ahmershahdev/holicast)
