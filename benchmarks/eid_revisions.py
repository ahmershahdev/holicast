"""Compare calculated Eid dates against documented national announcements."""

from datetime import date, timedelta

import pandas as pd

from holicast.calendars import hijri_day
from holicast.uncertainty import DateRevision

PAKISTAN = (
    ("2019-06-05", "2019-06-04", "https://www.dawn.com/news/1486501"),
    ("2020-05-24", "2020-05-23", "https://www.dawn.com/news/1559159"),
    ("2021-05-13", "2021-05-12", "https://www.dawn.com/news/1623500"),
    ("2022-05-03", "2022-05-01", "https://www.dawn.com/news/1687749"),
    ("2023-04-22", "2023-04-20", "https://www.dawn.com/news/1748682"),
    ("2024-04-10", "2024-04-09", "https://www.dawn.com/news/1826713"),
    ("2025-03-31", "2025-03-30", "https://www.dawn.com/news/1901319"),
    ("2026-03-21", "2026-03-19", "https://www.dawn.com/news/1983722"),
)
BANGLADESH = (
    (
        "2019-06-05",
        "2019-06-05",
        "https://www.thedailystar.net/politics/bnp-slams-bangladesh-govt-confusion-over-moon-sighting-of-eid-ul-fitr-1753504",
    ),
    (
        "2020-05-25",
        "2020-05-23",
        "https://bdnews24.com/amp/story/bangladesh%2Fbangladesh-to-celebrate-eid-ul-fitr-monday-amid-contagion-risks",
    ),
    (
        "2021-05-14",
        "2021-05-12",
        "https://www.unb.com.bd/category/Bangladesh/eid-ul-fitr-on-friday-as-shawwal-moon-not-sighted/68925",
    ),
    (
        "2022-05-03",
        "2022-05-01",
        "https://www.thedailystar.net/news/bangladesh/news/shawwal-moon-not-seen-eid-may-3-3016426",
    ),
    (
        "2023-04-22",
        "2023-04-21",
        "https://www.dhakatribune.com/bangladesh/309522/bangladesh-to-celebrate-eid-ul-fitr-saturday",
    ),
    (
        "2024-04-11",
        "2024-04-09",
        "https://unb.com.bd/category/Bangladesh/moon-not-sighted-in-bangladesh-eid-ul-fitr-on-april-11/133805",
    ),
    (
        "2025-03-31",
        "2025-03-30",
        "https://d11.thedailystar.net/news/bangladesh/news/eid-tomorrow-moon-sighted-3860926",
    ),
    (
        "2026-03-21",
        "2026-03-20",
        "https://online-d11.thedailystar.net/news/bangladesh/news/dhaka-wears-deserted-look-amid-rain-eid-exodus-4132896",
    ),
)


def revisions(country="PK"):
    result = []
    announcements = {"PK": PAKISTAN, "BD": BANGLADESH}[country]
    for observed, publication, source in announcements:
        confirmed = date.fromisoformat(observed)
        candidates = [confirmed + timedelta(days=offset) for offset in range(-3, 4)]
        estimated = next(
            candidate
            for candidate in candidates
            if (hijri_day(candidate).month, hijri_day(candidate).day) == (10, 1)
        )
        result.append((DateRevision(estimated, confirmed, date.fromisoformat(publication)), source))
    return tuple(result)


def revision_table():
    return pd.DataFrame(
        [
            {
                "country": country,
                "estimated": revision.estimated,
                "confirmed": revision.confirmed,
                "known_at": revision.known_at,
                "difference_days": (revision.confirmed - revision.estimated).days,
                "source": source,
            }
            for country in ("PK", "BD")
            for revision, source in revisions(country)
        ]
    )


if __name__ == "__main__":
    print(revision_table().to_string(index=False))
