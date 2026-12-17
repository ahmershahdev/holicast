---
description: Versioned electricity datasets, licensing, historical Eid announcements and calendar publication cutoffs.
---

# Data sources

CLI downloads and prepared datasets are written within the checkout?s `data/` directory.

## Germany

Open Power System Data, Time series, version 2020-10-06. The applicable reuse terms are the [ENTSO-E Transparency Platform data reuse terms](https://transparency.entsoe.eu/content/static_content/Static%20content/terms%20and%20conditions/201030_TP%20list%20of%20data.pdf). OPSD records the dataset's attribution and data source in the [versioned package metadata](https://data.open-power-system-data.org/time_series/2020-10-06/). The project uses the hourly German actual load column, `DE_load_actual_entsoe_transparency`. The download is checked against the SHA-256 digest published in the [data package manifest](https://data.open-power-system-data.org/time_series/2020-10-06/datapackage.json).

The example calendar uses the five recurring fixed-date nationwide holidays in the [2017 DAAD guide, page 122](https://www2.daad.de/medien/deutschland/nach-deutschland/publikationen/ziel_deutschland_en_2017.pdf#page=122). A conservative calendar availability cutoff of 2017-12-31 is used for the 2018 onward experiment. Movable holidays are outside the selected event set.

## Türkiye

Gökçe Kurucu, Turkish electricity data, version 1, 2024. [DOI 10.17632/7z3fndwnjv.1](https://data.mendeley.com/datasets/7z3fndwnjv/1). CC BY 4.0. Hourly electricity variables for 2015–2020, sourced from EPİAŞ. The benchmark uses `total`, the aggregate market supply series. Input timestamps use Istanbul civil time, restricted to 2018 onward. The seven full-day fixed national holidays come from [Law No. 2429](https://mevzuat.adalet.gov.tr/mevzuat/104952), with a conservative availability cutoff of 2017-12-31. The version 1 CSV download is verified against the published SHA-256 digest.

## Calendar vintages

The `holidays` library provides a current calendar snapshot. Historical announcements must be supplied as dated observations. Estimated Ramadan phases use Umm al-Qura calculations and do not represent local moon-sighting confirmations. Keep raw downloads and derived data outside version control.

For Pakistan and Bangladesh, `python -m benchmarks.eid_revisions` compares retrospectively calculated Umm al-Qura dates with nationally announced Eid dates. Each record has a publication date and a link to the reporting source. The reports document actual announcements. The calculated dates are retrospective algorithmic estimates whose original calendar vintage has not been archived, so use this comparison as an exploratory sensitivity analysis. Local celebrations may differ from national announcements.

The 2019–2026 Pakistan sample contains three agreements with the calculated date and five confirmations one civil day later. All eight Bangladesh confirmations were one day later. With one prior count for each of −1, 0 and +1, these records yield candidate weights of 1/11, 4/11 and 6/11 for Pakistan and 1/11, 1/11 and 9/11 for Bangladesh. Dated sources for both countries are encoded in the reproducible script.
