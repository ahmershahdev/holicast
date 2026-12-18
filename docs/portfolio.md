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

## Portfolio resources

[Portfolio project](https://ahmershah.dev/projects/holicast) · [Narrated walkthrough (1:16)](https://ahmershah.dev/projects/holicast/walkthrough-720.mp4) · [Case study](https://ahmershah.dev/blogs/holicast-case-study-calendar-aware-forecasting) · [Technical article](https://ahmershah.dev/blogs/a-holiday-date-is-not-enough-for-a-forecast)

The narrated portfolio walkthrough covers the architecture, actual benchmark results and limitations, including the Turkish market series where seasonal naive performed best.

## Source mirrors

[GitLab](https://gitlab.com/ahmershahdev/holicast) · [Codeberg](https://codeberg.org/ahmershahdev/holicast) · [Bitbucket](https://bitbucket.org/ahmershahdev/holicast)

The mirrors preserve the GitHub source history and release tag.

## Maintainer

[Ahmer Shah](https://ahmershah.dev) · [Email](mailto:support@ahmershah.dev) · [Source code](https://github.com/ahmershahdev/holicast)
